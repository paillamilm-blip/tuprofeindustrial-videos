"""Temas visuales: todo lo que define cómo se ve un video (marco, colores, letras, fondo, subtítulos).

- Los temas incluidos están en ``plantillas/temas/``: la familia Consola neón, una variante por cada
  forma de contenido (paso a paso, error, mito, dato y reto). Cada forma elige la suya sola.
- Los 20 estilos anteriores viven en ``plantillas/temas/archivo/``: no se listan ni se sugieren, pero
  siguen funcionando si algo los pide por su nombre (un guion con ``tema:``, ``--tema`` o un video viejo
  que se rehace). Para volver a usar uno, basta con moverlo de vuelta a ``plantillas/temas/``.
- Los temas propios (creados en el panel) viven en ``mis_ajustes/temas/``. Git ignora esa carpeta, así
  que actualizar el motor nunca choca con ellos. Si un tema propio tiene el mismo nombre que uno
  incluido, se usa el propio.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any, Literal

import yaml
from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator

from .config import Colores, ColoresMateria, EstiloSubtitulos, Marca, _validar_hex
from .entorno import PAQUETE, PLANTILLAS_DIR, raiz_proyecto
from .errores import ErrorMotor
from .tipografia import existe

TEMAS_DIR = PLANTILLAS_DIR / "temas"
ARCHIVO_DIR = TEMAS_DIR / "archivo"  # los estilos retirados: se cargan por nombre, no se ofrecen
FONDOS_DIR = PAQUETE / "assets" / "fondos"
TEMA_POR_DEFECTO = "consola_pasos"

# ------------------------------------------------------------------------------------------
# El estilo sugerido: el ÚNICO lugar del motor que decide cómo se ve un video que nadie eligió.
# Lo usan el render, la vista previa, el QC y la tarjeta «Así está armado». Solo estilos que ya
# existen en plantillas/temas/ (una prueba lo exige): estas tablas eligen, no crean nada.
#
# Regla de la familia Consola neón: la FORMA de entregar el contenido decide el estilo. La materia
# y los dibujos ya no cambian la apariencia: todos los videos comparten letra, fondo oscuro y
# estructura, y solo el color y las herramientas dicen qué tipo de video es.
# ------------------------------------------------------------------------------------------

NOMBRE_CATEGORIA = {"matematicas": "Matemáticas", "fisica": "Física", "ingenieria": "Ingeniería"}

# 1° El molde: relación 1 a 1 estricta entre los 6 moldes y los 6 temas oficiales de Instagram.
TEMA_POR_MOLDE: dict[str, str] = {
    "pov": "consola_pasos",
    "tres_errores": "consola_error",
    "mito_realidad": "pizarra_cuadriculada",
    "nadie_te_enseno": "pizarra_acrilica",
    "reto": "consola_reto",
    "dato_nocturno": "consola_noche",
}
MOTIVO_POR_MOLDE = {
    "pov": "Un paso a paso: desarrollo con tabs numeradas en cian.",
    "tres_errores": "Tres errores: se tachan en rojo y el contador lleva la cuenta.",
    "mito_realidad": "Mito vs realidad: contraste en hoja cuadriculada morada con tachado rojo seco.",
    "nadie_te_enseno": "Síntesis o verificación: pizarra acrílica blanca de alto impacto.",
    "reto": "Un reto: pasos numerados en verde y barra de cuenta regresiva.",
    "dato_nocturno": "Dato: curiosidades y divulgación en Blackprint (2D o 3D).",
}

# 2° Sin molde, si corrige un error típico.
TEMA_DE_ERROR = "consola_error"
MOTIVO_DE_ERROR = "Corrige un error típico: el rojo eléctrico de alerta lo marca."

# 3° Sin molde ni error: es un ejercicio paso a paso.
TEMA_DE_PASOS = "consola_pasos"
MOTIVO_DE_PASOS = "Un ejercicio paso a paso: pasos numerados y panel que acumula."

# Los 6 temas oficiales de Instagram + cuaderno_del_profe (7 temas oficiales del motor).
FAMILIA: tuple[str, ...] = (
    "consola_pasos",
    "consola_error",
    "pizarra_cuadriculada",
    "consola_reto",
    "consola_noche",
    "pizarra_acrilica",
)
TEMAS_OFICIALES: tuple[str, ...] = (*FAMILIA, "cuaderno_del_profe")

# ------------------------------------------------------------------------------------------
# El color heredado entre canales (GEMINI.md §7.A).
# ------------------------------------------------------------------------------------------

FAMILIA_DE_ESTILO: dict[str, str] = {
    "consola_pasos": "cian",
    "consola_error": "rojo",
    "pizarra_cuadriculada": "morado",
    "consola_reto": "verde",
    "consola_noche": "ambar",
    "noche": "ambar",
    "dato_nocturno": "ambar",
    "pizarra_acrilica": "azul",
    "cuaderno_del_profe": "azul",
    "consola_dato": "azul",
}

# Cada familia en la versión que se lee sobre fondo claro (las seis dan ≥4,5:1 sobre #F8FAFC con la
# fórmula WCAG). Los hex de la Consola están elegidos para el negro: el oro #F59E0B da 2,05:1 sobre el
# blanco hielo y el texto desaparece; el cian #0284C7 se queda en 3,91:1, por eso se baja a sky-700.
ACENTO_CLARO: dict[str, str] = {
    "rojo": "#B91C1C",
    "cian": "#0369A1",
    "azul": "#2563EB",
    "morado": "#7E22CE",
    "verde": "#15803D",
    "ambar": "#C2410C",
}

# Color exacto de cada pilar oficial (para chips, subtítulos activos con borde #000000 y resaltador).
COLOR_PILAR: dict[str, str] = {
    "cian": "#38BDF8",
    "rojo": "#EF4444",
    "morado": "#7E22CE",
    "verde": "#22C55E",
    "ambar": "#F59E0B",
    "azul": "#2563EB",
}
ACENTO_OSCURO: dict[str, str] = {
    "rojo": "#F87171",
    "cian": "#38BDF8",
    "azul": "#60A5FA",
    "morado": "#C084FC",
    "verde": "#4ADE80",
    "ambar": "#FBBF24",
}

ROTULO_POR_FAMILIA: dict[str, str] = {
    "cian": "PASO A PASO",
    "rojo": "3 ERRORES",
    "morado": "MITO",
    "verde": "RETO",
    "ambar": "DATO",
    "azul": "SÍNTESIS",
}

ROTULO_POR_MOLDE: dict[str, str] = {
    "pov": "PASO A PASO",
    "tres_errores": "3 ERRORES",
    "mito_realidad": "MITO",
    "reto": "RETO",
    "dato_nocturno": "DATO",
    "nadie_te_enseno": "SÍNTESIS",
}

DEGRADADO_EXTERIOR_POR_FAMILIA: dict[str, list[str]] = {
    "verde": ["#0B3B24", "#041F12"],
    "rojo": ["#4A0D0D", "#1E0505"],
    "morado": ["#2E1065", "#12062B"],
    "ambar": ["#451A03", "#1C0A01"],
    "cian": ["#0C4A6E", "#041B2B"],
    "azul": ["#0B3B5C", "#04131F"],
}

# Las palabras cortas que los guiones usan para nombrar la familia.
_ALIAS_DE_FAMILIA: dict[str, str] = {
    "rojo": "rojo",
    "error": "rojo",
    "mito": "morado",
    "morado": "morado",
    "reto": "verde",
    "verde": "verde",
    "pasos": "cian",
    "cian": "cian",
    "azul": "azul",
    "ambar": "ambar",
    "oro": "ambar",
}


def familia_de_nombre(valor: str | None) -> str | None:
    """La familia de color que dice un nombre: un estilo, un tema de la otra red o una palabra suelta."""
    nombre = str(valor or "").strip().lower()
    if not nombre:
        return None
    if nombre in FAMILIA_DE_ESTILO:
        return FAMILIA_DE_ESTILO[nombre]
    return _ALIAS_DE_FAMILIA.get(nombre)


def acento_heredado(guion: Any, clave: str | None) -> str | None:
    """El hex que el guion pide prestado, o ``None`` si le toca su propio color.

    Pide prestado cuando ``portada: estilo:`` nombra una familia distinta de la del estilo del video:
    un TikTok en ``pizarra_acrilica`` (azul) con ``estilo: ambar`` toma el ámbar del reel de su día.
    """
    pedida = familia_de_nombre(getattr(getattr(guion, "portada", None), "estilo", None))
    if pedida is None or pedida == familia_de_nombre(clave):
        return None
    return ACENTO_CLARO.get(pedida)


class EstiloSugerido(BaseModel):
    """Qué estilo lleva un video y por qué, en una frase que se le puede mostrar a una persona."""

    model_config = ConfigDict(frozen=True)

    clave: str
    razon: str
    origen: Literal["guion", "molde", "error", "forma"]


def sugerir_tema(
    *,
    molde: str | None = None,
    categoria: str | None = None,
    dibujos: set[str] | frozenset[str] = frozenset(),
    con_error: bool = False,
    de_siempre: str | None = None,
) -> EstiloSugerido:
    """El estilo que le toca a un video según la Cascada Inteligente:

    1° Por molde (cada forma tiene su estilo específico).
    2° Si contiene sólidos 3D y no tiene molde -> pizarra_acrilica (Blanco Acrílico).
    3° Si corrige un error típico sin molde -> consola_error (Rojo Alerta).
    4° Todo lo demás (paso a paso, álgebra, sin molde) -> consola_pasos (Cian Eléctrico).
    """
    del categoria, de_siempre
    if molde in TEMA_POR_MOLDE:
        return EstiloSugerido(clave=TEMA_POR_MOLDE[molde], razon=MOTIVO_POR_MOLDE[molde], origen="molde")
    if "solido_3d" in dibujos:
        return EstiloSugerido(
            clave="pizarra_acrilica",
            razon="Geometría 3D: la pizarra acrílica blanca aporta luz y volumen.",
            origen="forma",
        )
    if con_error:
        return EstiloSugerido(clave=TEMA_DE_ERROR, razon=MOTIVO_DE_ERROR, origen="error")
    return EstiloSugerido(clave=TEMA_DE_PASOS, razon=MOTIVO_DE_PASOS, origen="forma")


def sugerir_tema_de_guion(guion: Any, marca: Marca | None = None) -> EstiloSugerido:
    """La sugerencia para un guion ya escrito: lee su molde, sus dibujos, sus errores y su materia."""
    pasos = list(getattr(guion, "pasos", None) or [])
    dibujos = {str(p.visual.tipo) for p in pasos if getattr(p, "visual", None) is not None}
    gancho = getattr(guion, "gancho", None)
    if getattr(gancho, "visual", None) is not None:
        dibujos.add(str(gancho.visual.tipo))
    return sugerir_tema(
        molde=getattr(guion, "molde", None),
        categoria=getattr(guion, "categoria", None),
        dibujos=dibujos,
        con_error=any(getattr(p, "error", False) for p in pasos),
        de_siempre=marca.tema if marca else None,
    )


def estilo_del_guion(guion: Any, marca: Marca | None = None) -> EstiloSugerido:
    """El estilo con que saldrá el guion: el que se eligió en QC (``tema:``) o, si no, el sugerido."""
    elegido = str(getattr(guion, "tema", None) or "").strip()
    if elegido:
        return EstiloSugerido(clave=elegido, razon="Elegido por ti en Aprobación de Guiones.", origen="guion")
    return sugerir_tema_de_guion(guion, marca)


def cuando_se_sugiere(clave: str) -> list[str]:
    """En qué videos sugiere el motor este estilo, en frases cortas (para el catálogo de estilos)."""
    from .moldes import nombre_molde

    casos = [f"molde {nombre_molde(m)}" for m, t in TEMA_POR_MOLDE.items() if t == clave]
    if clave == TEMA_DE_ERROR:
        casos.append("videos que corrigen un error")
    if clave == TEMA_DE_PASOS:
        casos.append("ejercicios sin molde")
    return casos


def resolver_tema(manual: str | None, guion: Any | None, marca: Marca) -> str:
    """Qué estilo lleva un video, en cascada.

    1° Lo que se pidió en la llamada (``--tema`` en la Terminal). 2° El ``tema:`` del guion (lo que
    se eligió en QC). 3° El sugerido para ese video (``sugerir_tema``: molde, error, paso a paso).
    Sin guion (vista previa, subtitular un video externo): el ``tema:`` de marca.yaml.
    """
    if manual and str(manual).strip():
        return str(manual).strip()
    if guion is None:
        return (marca.tema or TEMA_POR_DEFECTO).strip()
    return estilo_del_guion(guion, marca).clave


_ID_VALIDO = re.compile(r"[A-Za-z0-9_-]{1,80}")


class _Base(BaseModel):
    model_config = ConfigDict(extra="forbid")


class FuenteRol(_Base):
    familia: str = "Montserrat"
    # "conservar" = cada texto usa su propio grosor (como el estilo original); o NORMAL, BOLD, HEAVY…
    grosor: str = "conservar"
    mayusculas: bool = False
    escala: float = Field(default=1.0, ge=0.5, le=2.0)

    @field_validator("familia")
    @classmethod
    def _familia(cls, v: str) -> str:
        if not existe(v):
            from .tipografia import FAMILIAS

            raise ValueError(f"no tengo la letra «{v}»; opciones: {', '.join(FAMILIAS)}")
        return v


class Tipografia(_Base):
    titulos: FuenteRol = FuenteRol()
    texto: FuenteRol = FuenteRol()


class ColoresTema(_Base):
    fondo: str = "#0B1220"
    panel: str = "#121B2F"
    borde: str = "#24324F"
    titulos: str = "#F8FAFC"
    texto: str = "#F8FAFC"
    formulas: str = "#F8FAFC"
    tenue: str = "#94A3B8"
    acento: str = "#FFC72C"
    exito: str = "#22C55E"
    cuadricula: str = "#38BDF8"
    error: str = "#EF4444"  # la ✗ y la nota del paso "error típico"

    _hex = field_validator("*")(classmethod(lambda cls, v: _validar_hex(v)))


class Nota(_Base):
    """Estilo de la nota pequeña sobre cada fórmula ("Despejamos t")."""

    rol: Literal["texto", "titulos"] = "texto"
    escala: float = Field(default=1.0, ge=0.5, le=2.5)
    color: Literal["materia", "titulos", "acento"] = "materia"


class Fondo(_Base):
    tipo: Literal["cuadricula", "imagen", "color", "degradado"] = "cuadricula"
    imagen: str = "difuminado"  # incluida (assets/fondos/) o propia (mis_ajustes/fondos/)
    degradado: list[str] = ["#1E3A8A", "#0B1220"]

    _hex = field_validator("degradado")(classmethod(lambda cls, v: [_validar_hex(c) for c in v]))


class Hoja(_Base):
    """La hoja cuadriculada del marco "hoja" (textos vacíos = no se muestran)."""

    encabezado: str = "HOJA DE DESARROLLO"
    etiqueta: str = "Notas"
    fecha: str = "Fecha:"
    color: str = "#FFFFFF"
    lineas: str = "#D4D4D4"
    cuadricula: bool = True

    _hex = field_validator("color", "lineas")(classmethod(lambda cls, v: _validar_hex(v)))


class Animacion(_Base):
    # "plumon": los títulos y notas se escriben trazo a trazo, como con un plumón
    titulos: Literal["aparecer", "plumon"] = "aparecer"


class Gramatica(_Base):
    """La gramática visual estilo XCris; apagada por defecto para no tocar los temas de hoy."""

    tabs: bool = False
    panel: bool = False
    mapa_color: bool = False
    micro: bool = False
    paleta_pasos: list[str] = Field(default_factory=list)

    _hex = field_validator("paleta_pasos")(classmethod(lambda cls, v: [_validar_hex(c) for c in v]))

    def paleta(self, colores: ColoresTema) -> list[str]:
        return self.paleta_pasos or colores_distintos(
            [colores.acento, colores.cuadricula, colores.exito, colores.error, colores.tenue], colores.panel
        )


# Los acentos sobrios de la familia Consola: de acá salen los colores que faltan cuando el tema repite
# uno (en Reto el acento ES el verde del éxito; en Error, el rojo del error).
ACENTOS_DE_RESPALDO = ("#6FA8DC", "#D4B26A", "#7DB894", "#A399C9", "#D27A72", "#7FC4C0", "#C99A6B")
DISTANCIA_MINIMA = 45  # en RGB: menos que esto, dos porciones de una torta se leen como una sola


def _rgb_de(color: str) -> tuple[int, int, int]:
    h = color.lstrip("#")[:6]
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def _distancia(a: str, b: str) -> float:
    return sum((x - y) ** 2 for x, y in zip(_rgb_de(a), _rgb_de(b), strict=True)) ** 0.5


def colores_distintos(colores: list[str], papel: str | None = None, cuantos: int | None = None) -> list[str]:
    """Los colores en el mismo orden, sin los que se confunden con uno anterior (ni con el papel).

    Si quedan menos de ``cuantos`` (por defecto, los que llegaron), se completan con los acentos de
    la familia que sí se distinguen. Sirve a la torta, las barras y el mapa de colores de los pasos.
    """
    cuantos = cuantos or len(colores)
    salida: list[str] = []
    for color in [*colores, *ACENTOS_DE_RESPALDO]:
        try:
            lejos_del_papel = papel is None or _distancia(color, papel) >= DISTANCIA_MINIMA
            lejos = all(_distancia(color, otro) >= DISTANCIA_MINIMA for otro in salida)
        except (ValueError, IndexError):
            continue  # un color con nombre (no hex) no se puede comparar: se salta
        if lejos and lejos_del_papel:
            salida.append(color)
        if len(salida) >= cuantos:
            break
    return salida or list(colores)


BANDA_PANEL_POR_DEFECTO = 1.9  # la banda que reservan los estilos que no declaran la suya


class Layout(_Base):
    """Diagramación vertical del cuadro.

    Los ``y_...`` vacíos (``None``) son las zonas del marco (pizarra u hoja), que es lo que usa hoy
    cada tema: así un YAML que no menciona ``layout`` se ve exactamente igual que antes.
    """

    y_cabecera: float | None = None  # la línea de la marca y la materia
    y_zona_enunciado: float | None = None  # techo de la zona de trabajo (donde arranca el enunciado)
    y_zona_pasos: float | None = None  # piso de la zona de trabajo (donde se detiene la pila de pasos)
    banda_subtitulo: float = 0.28  # el tramo de abajo que se lleva el subtítulo quemado
    banda_panel: float = Field(default=0.0, ge=0.0, le=2.0)  # alto del panel persistente de la gramática
    aire_dibujo: float = 0.28  # el respiro entre el techo del dibujo y la línea más baja de los pasos


class MusicaTema(_Base):
    """La cama musical del estilo: un archivo propio, con su volumen e inicio opcionales."""

    archivo: str = ""
    volumen: float | None = None
    inicio: float | None = None


class Tema(_Base):
    nombre: str
    descripcion: str = ""
    marco: Literal["pizarra", "hoja"] = "pizarra"
    # Compatibilidad: colores, materias y subtítulos salen de marca.yaml (estilo original)
    usar_marca: bool = False
    colores: ColoresTema = ColoresTema()
    materias: ColoresMateria = ColoresMateria()
    tipografia: Tipografia = Tipografia()
    nota: Nota = Nota()
    formulas_negrita: bool = True
    fondo: Fondo = Fondo()
    hoja: Hoja = Hoja()
    subtitulos: EstiloSubtitulos = EstiloSubtitulos()
    animacion: Animacion = Animacion()
    layout: Layout = Layout()
    emojis: bool = True
    # El halo de los trazos brillantes que pone postproduccion.py al armar el video final
    resplandor: bool = False
    gramatica: Gramatica = Gramatica()
    # El rótulo del rincón superior derecho («DATO», «MITO»…): dice qué tipo de video es desde el
    # primer segundo. Vacío = el nombre de la materia, como siempre. Solo en el marco «pizarra».
    rotulo: str = Field(default="", max_length=14)
    # Música del estilo: si trae archivo, manda sobre la cama sintetizada de marca.yaml
    musica: MusicaTema = MusicaTema()


def temas_usuario_dir() -> Path:
    return raiz_proyecto() / "mis_ajustes" / "temas"


def fondos_usuario_dir() -> Path:
    return raiz_proyecto() / "mis_ajustes" / "fondos"


def id_tema(nombre: str) -> str:
    """Nombre de archivo a partir de un nombre visible: "Mi Tema 2" → "mi_tema_2"."""
    from .guion import sin_tildes

    return re.sub(r"[^a-z0-9]+", "_", sin_tildes(nombre.lower())).strip("_") or "tema"


def _rutas(identificador: str) -> list[Path]:
    if not _ID_VALIDO.fullmatch(identificador):  # nunca una ruta como «../otra_carpeta»
        return []
    alias = {
        "consola_dato": "pizarra_acrilica",
        "noche": "consola_noche",
        "datos_nocturnos": "consola_noche",
        "dato_nocturno": "consola_noche",
    }
    clave = alias.get(identificador, identificador)
    rutas = [
        temas_usuario_dir() / f"{clave}.yaml",
        TEMAS_DIR / f"{clave}.yaml",
    ]
    if ARCHIVO_DIR.exists():
        rutas.append(ARCHIVO_DIR / f"{clave}.yaml")
    return rutas


def existe_tema(identificador: str) -> bool:
    return any(ruta.exists() for ruta in _rutas(identificador.strip()))


def listar_temas() -> list[tuple[str, Tema, bool]]:
    """(id, tema, es_propio) de todos los temas válidos; primero los incluidos."""
    vistos: dict[str, tuple[str, Tema, bool]] = {}
    for carpeta, propio in ((TEMAS_DIR, False), (temas_usuario_dir(), True)):
        if not carpeta.exists():
            continue
        # La familia en su orden (paso a paso, error, mito, dato, reto); lo demás, alfabético.
        orden = {clave: i for i, clave in enumerate(FAMILIA)}
        for ruta in sorted(carpeta.glob("*.yaml"), key=lambda r: (orden.get(r.stem, len(orden)), r.stem)):
            try:
                vistos[ruta.stem] = (ruta.stem, _leer(ruta), propio)
            except ErrorMotor:
                continue  # un tema propio dañado no debe impedir listar los demás
    return list(vistos.values())


def _leer(ruta: Path) -> Tema:
    try:
        datos = yaml.safe_load(ruta.read_text(encoding="utf-8")) or {}
        return Tema.model_validate(datos)
    except (yaml.YAMLError, ValidationError) as e:
        if isinstance(e, ValidationError):
            detalle = "; ".join(f"{'.'.join(map(str, err['loc']))}: {err['msg']}" for err in e.errors())
        else:
            detalle = str(e)
        raise ErrorMotor(f"El tema {ruta.name} tiene un error: {detalle}") from e


def _con_marca(tema: Tema, marca: Marca) -> Tema:
    c: Colores = marca.colores
    colores = ColoresTema(
        fondo=c.fondo, panel=c.panel, borde=c.borde, titulos=c.texto, texto=c.texto, formulas=c.texto,
        tenue=c.tenue, acento=c.acento, exito=c.exito, cuadricula=c.cuadricula,
    )  # fmt: skip
    return tema.model_copy(
        update={"colores": colores, "materias": marca.materias, "subtitulos": marca.subtitulos}
    )


def cargar_tema(identificador: str | None, marca: Marca) -> Tema:
    identificador = (identificador or marca.tema or TEMA_POR_DEFECTO).strip()
    for ruta in _rutas(identificador):
        if ruta.exists():
            tema = _leer(ruta)
            return _con_marca(tema, marca) if tema.usar_marca else tema
    opciones = ", ".join(t for t, _, _ in listar_temas())
    raise ErrorMotor(f"No existe el tema «{identificador}».", ayuda=f"Temas disponibles: {opciones}")


def heredar_acento(tema: Tema, guion: Any, clave: str | None) -> Tema:
    """Aplica la herencia cromática del pilar y el modo técnico en ``cuaderno_del_profe`` / pizarras.

    En ``cuaderno_del_profe``:
    - Todas las fórmulas, flechas y textos finos permanecen en negro puro ``#000000`` sin contorno.
    - Los elementos gruesos (subtítulos activos, chips y encabezados) y el resaltador de baja opacidad
      heredan el color exacto del pilar con contorno negro ``#000000``.
    - ``modo_tecnico: true`` cambia subtítulos de ``Bangers`` a ``Montserrat Black 84 pt`` (máx. 3 pal., y=0.74).
    """
    es_cuaderno = (clave or "") == "cuaderno_del_profe"
    molde_g = str(getattr(guion, "molde", "") or "").strip()
    pedida = familia_de_nombre(getattr(getattr(guion, "portada", None), "estilo", None))
    if es_cuaderno and pedida is None and molde_g in TEMA_POR_MOLDE:
        pedida = familia_de_nombre(TEMA_POR_MOLDE[molde_g])

    modo_tecnico = bool(getattr(guion, "modo_tecnico", False))
    if es_cuaderno:
        copia = tema.model_copy(deep=True)
        fam = pedida or "azul"
        color_pilar = COLOR_PILAR.get(fam, "#2563EB")
        copia.colores = copia.colores.model_copy(
            update={
                "titulos": "#000000",
                "texto": "#000000",
                "formulas": "#000000",
                "acento": color_pilar,
            }
        )
        if fam in ROTULO_POR_FAMILIA:
            copia.rotulo = ROTULO_POR_FAMILIA[fam]
        if copia.fondo.tipo == "degradado" and fam in DEGRADADO_EXTERIOR_POR_FAMILIA:
            copia.fondo = copia.fondo.model_copy(update={"degradado": DEGRADADO_EXTERIOR_POR_FAMILIA[fam]})
        copia.materias = copia.materias.model_copy(
            update={"matematica": color_pilar, "fisica": color_pilar, "ingenieria": color_pilar}
        )
        sub_updates: dict[str, Any] = {
            "color_activo": color_pilar,
            "color_borde": "#000000",
            "borde": 6,
            "sombra": 0,
            "posicion_y": 0.74,
            "max_palabras": 3,
        }
        if modo_tecnico:
            sub_updates.update({"fuente": "Montserrat Black", "tamano": 84, "max_caracteres": 18})
            copia.emojis = False
        copia.subtitulos = copia.subtitulos.model_copy(update=sub_updates)
        return copia

    prestado = acento_heredado(guion, clave)
    propio = tema.colores.acento.upper()
    if prestado is None or prestado.upper() == propio:
        if modo_tecnico:
            copia = tema.model_copy(deep=True)
            copia.emojis = False
            copia.subtitulos = copia.subtitulos.model_copy(
                update={"fuente": "Montserrat Black", "tamano": 84, "max_palabras": 3, "posicion_y": 0.74}
            )
            return copia
        return tema
    copia = tema.model_copy(deep=True)
    copia.colores = copia.colores.model_copy(update={"acento": prestado})
    copia.subtitulos = copia.subtitulos.model_copy(
        update={"color_activo": prestado, "posicion_y": 0.74, "max_palabras": 3}
    )
    if pedida in ROTULO_POR_FAMILIA:
        copia.rotulo = ROTULO_POR_FAMILIA[pedida]
    if copia.marco == "hoja" and copia.fondo.tipo == "degradado" and pedida in DEGRADADO_EXTERIOR_POR_FAMILIA:
        copia.fondo = copia.fondo.model_copy(update={"degradado": DEGRADADO_EXTERIOR_POR_FAMILIA[pedida]})
    materias = copia.materias.model_dump()
    copia.materias = copia.materias.model_copy(
        update={m: prestado for m, v in materias.items() if v.upper() == propio}
    )
    return copia


def guardar_tema(identificador: str, tema: Tema) -> Path:
    destino = temas_usuario_dir() / f"{id_tema(identificador)}.yaml"
    datos = tema.model_dump(mode="json")
    destino.write_text(yaml.safe_dump(datos, allow_unicode=True, sort_keys=False), encoding="utf-8")
    return destino


def ruta_fondo(nombre: str) -> Path:
    for candidato in (fondos_usuario_dir() / f"{nombre}.png", FONDOS_DIR / f"{nombre}.png", Path(nombre)):
        if candidato.exists():
            return candidato
    raise ErrorMotor(
        f"No encuentro la imagen de fondo «{nombre}».", ayuda="Elige otro fondo en el panel (Estilos)."
    )
