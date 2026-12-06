"""Los seis pilares de contenido: la capa editorial que une color, redes, molde y tema.

La fuente de verdad es ``plantillas/pilares.yaml``. Este módulo la valida contra los catálogos que ya
existen (``moldes.py``, ``temas.py``) y la ofrece como consulta de solo lectura: no escribe guiones,
no toca renders y no programa nada. Sirve para que Instagram y TikTok de una misma idea se armen desde
la misma decisión editorial.

Reglas por red (las aplica ``pareja.plan_de_pareja``):
- Instagram usa el tema del molde.
- TikTok mantiene ``pizarra_acrilica`` y toma el acento del pilar.

Las conductas de ``parametros`` (optimización en vivo, carrera A/B, cuenta atrás, zoom continuo y el
horario de ámbar) se declaran y se consultan. El horario es un dato editorial: el motor no lo programa.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

import yaml
from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator, model_validator

from .entorno import PLANTILLAS_DIR
from .errores import ErrorMotor
from .moldes import MOLDES, normalizar_molde
from .temas import FAMILIA_DE_ESTILO, TEMA_POR_MOLDE, existe_tema

PLANTILLA = PLANTILLAS_DIR / "pilares.yaml"
PIZARRA_TIKTOK = "pizarra_acrilica"
PILARES_POR_DEFECTO = ("cian", "rojo", "morado", "verde", "ambar", "azul")

_HEX = re.compile(r"^#[0-9A-Fa-f]{6}$")
_SLUG = re.compile(r"^[a-z][a-z0-9_]{1,30}$")
_HORA = re.compile(r"^([01]\d|2[0-3]):[0-5]\d$")


class Parametros(BaseModel):
    """Conductas que un pilar declara para una red. Son datos: no se ejecutan solas."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    optimizacion_en_vivo: bool = False
    carrera_ab: bool = False
    cuenta_atras_segundos: int | None = Field(default=None, ge=1, le=60)
    zoom_continuo: bool = False
    # Solo dato editorial (pilar ámbar). El motor no crea cron, cola ni publicación automática.
    horario_sugerido: str | None = None

    @field_validator("horario_sugerido")
    @classmethod
    def _hora(cls, valor: str | None) -> str | None:
        if valor and not _HORA.fullmatch(valor):
            raise ValueError(f"«{valor}» no es una hora HH:MM")
        return valor


class FormatoInstagram(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    descripcion: str = Field(min_length=1)
    tema: str  # el tema del molde; se valida contra TEMA_POR_MOLDE
    parametros: Parametros = Field(default_factory=Parametros)


class FormatoTikTok(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    descripcion: str = Field(min_length=1)
    pizarra: str = PIZARRA_TIKTOK
    acento: str  # la familia de color del pilar
    parametros: Parametros = Field(default_factory=Parametros)


class Pilar(BaseModel):
    """Un pilar con su color, sus dos formatos, su objetivo/KPI y su molde y tema sugeridos."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    id: str
    orden: int = Field(ge=1)
    nombre: str = Field(min_length=1)
    color: str
    hex: str
    rotulo: str = Field(min_length=1, max_length=20)
    objetivo: str = Field(min_length=1)
    kpi: str = Field(min_length=1)
    molde: str
    tema: str
    # Opcional: la familia de contenido de formatos.yaml cuando no se deduce del molde (azul → hacks).
    familia: str | None = None
    instagram: FormatoInstagram
    tiktok: FormatoTikTok

    @field_validator("id")
    @classmethod
    def _id(cls, valor: str) -> str:
        if not _SLUG.fullmatch(valor):
            raise ValueError(f"«{valor}» no es un id válido (minúsculas, números y guion bajo)")
        return valor

    @field_validator("hex")
    @classmethod
    def _hex(cls, valor: str) -> str:
        if not _HEX.fullmatch(valor):
            raise ValueError(f"«{valor}» no es un color #RRGGBB")
        return valor.upper()

    @model_validator(mode="after")
    def _coherente_con_los_catalogos(self) -> Pilar:
        if self.color not in FAMILIA_DE_ESTILO.values():
            opciones = ", ".join(sorted(set(FAMILIA_DE_ESTILO.values())))
            raise ValueError(f"color «{self.color}» desconocido; opciones: {opciones}")
        if self.molde not in MOLDES:
            raise ValueError(f"molde «{self.molde}» no existe en moldes.py")
        tema_del_molde = TEMA_POR_MOLDE.get(self.molde)
        if tema_del_molde is None:
            raise ValueError(f"el molde «{self.molde}» no tiene tema en TEMA_POR_MOLDE")
        if self.tema != tema_del_molde:
            raise ValueError(
                f"tema «{self.tema}» no corresponde al molde «{self.molde}» (debería ser «{tema_del_molde}»)"
            )
        if FAMILIA_DE_ESTILO.get(self.tema) != self.color:
            raise ValueError(
                f"el tema «{self.tema}» es de familia «{FAMILIA_DE_ESTILO.get(self.tema)}», "
                f"no de la familia «{self.color}»"
            )
        if not existe_tema(self.tema):
            raise ValueError(f"el tema «{self.tema}» no existe en plantillas/temas/")
        if not existe_tema(self.tiktok.pizarra):
            raise ValueError(f"la pizarra de TikTok «{self.tiktok.pizarra}» no existe en plantillas/temas/")
        if self.tiktok.pizarra != PIZARRA_TIKTOK:
            raise ValueError(f"TikTok debe usar «{PIZARRA_TIKTOK}», no «{self.tiktok.pizarra}»")
        if self.instagram.tema != self.tema:
            raise ValueError("Instagram debe usar el tema del molde declarado en el pilar")
        if self.tiktok.acento != self.color:
            raise ValueError("el acento de TikTok debe ser el color del pilar")
        if self.familia is not None:
            from .formatos import cargar_formatos

            familias = cargar_formatos()
            if self.familia not in familias:
                raise ValueError(
                    f"familia «{self.familia}» no existe en formatos.yaml; "
                    f"opciones: {', '.join(familias)}"
                )
            tema_familia = familias[self.familia].tema
            if tema_familia != self.tema:
                raise ValueError(
                    f"la familia «{self.familia}» usa el tema «{tema_familia}», no «{self.tema}»"
                )
        return self


@dataclass(frozen=True)
class PlanPilar:
    """Lo que un molde aporta a las dos redes, ya resuelto desde el pilar."""

    pilar: str
    molde: str
    familia: str
    tema_ig: str
    tema_tiktok: str
    # La familia de contenido de formatos.yaml, cuando el pilar la declara (azul → hacks).
    familia_contenido: str | None = None


def cargar_pilares(ruta: Path | None = None) -> dict[str, Pilar]:
    """Los pilares validados, del 1 al 6. Una ruta opcional sirve a las pruebas."""
    origen = ruta or PLANTILLA
    if not origen.exists():
        raise ErrorMotor(
            f"No encuentro la capa de pilares en {origen.name}.",
            ayuda="Restaura plantillas/pilares.yaml o revisa la instalación del motor.",
        )
    try:
        datos = yaml.safe_load(origen.read_text(encoding="utf-8")) or {}
    except yaml.YAMLError as e:
        raise ErrorMotor(f"Los pilares de {origen.name} tienen un error de YAML: {e}") from e
    crudos = datos.get("pilares") if isinstance(datos, dict) else None
    if not isinstance(crudos, dict) or not crudos:
        raise ErrorMotor(f"{origen.name} no trae la sección «pilares».")

    pilares: dict[str, Pilar] = {}
    for clave, valor in crudos.items():
        if not isinstance(valor, dict):
            raise ErrorMotor(f"El pilar «{clave}» de {origen.name} no es un bloque.")
        try:
            pilar = Pilar.model_validate(valor)
        except ValidationError as e:
            detalle = "; ".join(f"{'.'.join(map(str, err['loc']))}: {err['msg']}" for err in e.errors())
            raise ErrorMotor(f"El pilar «{clave}» de {origen.name} tiene un error: {detalle}") from e
        if pilar.id != clave:
            raise ErrorMotor(f"El pilar «{clave}» declara id «{pilar.id}»; deben coincidir.")
        pilares[clave] = pilar

    ordenes = [p.orden for p in pilares.values()]
    if len(set(ordenes)) != len(ordenes):
        raise ErrorMotor(f"Hay dos pilares con el mismo «orden» en {origen.name}.")
    return {p.id: p for p in sorted(pilares.values(), key=lambda p: p.orden)}


def listar_pilares() -> list[Pilar]:
    return list(cargar_pilares().values())


def pilar(clave: str) -> Pilar:
    pilares = cargar_pilares()
    if clave not in pilares:
        raise ErrorMotor(
            f"No conozco el pilar «{clave}».",
            ayuda=f"Opciones: {', '.join(pilares)}. Se ven con «tpi pilares».",
        )
    return pilares[clave]


def pilar_de_molde(molde: str | None) -> Pilar | None:
    clave = normalizar_molde(molde)
    if not clave:
        return None
    for p in cargar_pilares().values():
        if p.molde == clave:
            return p
    return None


def parametros_de(clave: str, red: Literal["instagram", "tiktok"]) -> Parametros:
    """Las conductas declaradas para una red. Ámbar devuelve su horario como dato, no como acción."""
    p = pilar(clave)
    return p.instagram.parametros if red == "instagram" else p.tiktok.parametros


def plan_de_pilar(molde: str | None) -> PlanPilar:
    """El plan de las dos redes para un molde, tomado del pilar que lo sostiene.

    Si un molde existiera sin pilar (extensión futura), mantiene el comportamiento anterior a esta
    capa: Instagram con su tema y TikTok en pizarra_acrilica con el color del tema.
    """
    clave = normalizar_molde(molde)
    if clave not in MOLDES:
        raise ErrorMotor(
            f"El molde «{molde}» no existe.",
            ayuda=f"Opciones: {', '.join(MOLDES)}.",
        )
    encontrado = pilar_de_molde(clave)
    if encontrado is not None:
        return PlanPilar(
            pilar=encontrado.id,
            molde=clave,
            familia=encontrado.color,
            tema_ig=encontrado.tema,
            tema_tiktok=encontrado.tiktok.pizarra,
            familia_contenido=encontrado.familia,
        )
    tema = TEMA_POR_MOLDE[clave]
    familia = FAMILIA_DE_ESTILO.get(tema)
    if not familia:
        raise ErrorMotor(
            f"El tema «{tema}» no tiene familia de color para la pareja.",
            ayuda="Revisa TEMA_POR_MOLDE y FAMILIA_DE_ESTILO en temas.py.",
        )
    return PlanPilar(pilar="", molde=clave, familia=familia, tema_ig=tema, tema_tiktok=PIZARRA_TIKTOK)


def tabla_para_ia() -> str:
    """La tabla de pilares, en markdown, para prompts editoriales."""
    lineas = ["| id | pilar | color | Instagram | TikTok | objetivo |", "|---|---|---|---|---|---|"]
    for p in listar_pilares():
        lineas.append(
            f"| `{p.id}` | {p.nombre} | {p.color} | {p.instagram.descripcion} | "
            f"{p.tiktok.descripcion} | {p.objetivo} |"
        )
    return "\n".join(lineas)
