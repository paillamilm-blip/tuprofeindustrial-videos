"""Configuración del motor: calidades de render y marca (``marca.yaml``)."""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

import yaml
from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator

from .entorno import raiz_proyecto
from .errores import ErrorMotor


@dataclass(frozen=True)
class Calidad:
    nombre: str
    ancho: int
    alto: int
    fps: int
    crf: int  # calidad H.264 final (menor = mejor)
    preset: str  # velocidad de codificación de FFmpeg


CALIDADES: dict[str, Calidad] = {
    # Para revisar rápido el ritmo y el contenido (4–6 veces más rápido).
    "borrador": Calidad("borrador", 540, 960, 15, 23, "veryfast"),
    # Para publicar en TikTok, Reels y Shorts.
    "final": Calidad("final", 1080, 1920, 30, 18, "medium"),
}

_HEX = re.compile(r"^#[0-9A-Fa-f]{6}$")


class _Base(BaseModel):
    model_config = ConfigDict(extra="forbid")


def _validar_hex(valor: str) -> str:
    if not _HEX.match(valor):
        raise ValueError(f"«{valor}» no es un color válido; usa el formato #RRGGBB (ej. #FFC72C)")
    return valor.upper()


def _validar_tono(valor: str) -> str:
    if not re.fullmatch(r"[+-]\d{1,3}Hz", valor):
        raise ValueError(f"«{valor}» no es un tono válido; usa un signo y Hz (ej. +25Hz o -10Hz)")
    return valor


class Colores(_Base):
    fondo: str = "#0B1220"
    panel: str = "#121B2F"
    borde: str = "#24324F"
    texto: str = "#F8FAFC"
    tenue: str = "#94A3B8"
    acento: str = "#FFC72C"
    exito: str = "#22C55E"
    cuadricula: str = "#38BDF8"

    _hex = field_validator("*")(classmethod(lambda cls, v: _validar_hex(v)))


class ColoresMateria(_Base):
    matematica: str = "#38BDF8"
    fisica: str = "#FB923C"
    ingenieria: str = "#FACC15"

    _hex = field_validator("*")(classmethod(lambda cls, v: _validar_hex(v)))


class Voz(_Base):
    proveedor: str = "edge"
    nombre: str = "es-CL-LorenzoNeural"
    velocidad: str = "+5%"
    tono: str = "+0Hz"
    # Solo con proveedor «gemini»: cómo tiene que sonar, en palabras (vacío = el del motor)
    estilo: str = ""

    _tono = field_validator("tono")(classmethod(lambda cls, v: _validar_tono(v)))


class Cama(_Base):
    """La cama musical bajo la voz: continua, para que nunca haya aire muerto."""

    activa: bool = True
    volumen: float = Field(default=0.18, ge=0.0, le=1.0)  # respecto a la voz (1 = igual de fuerte)
    archivo: str = ""  # un bucle propio (mp3/wav); vacío = la música libre de derechos que genera el motor
    estilo: Literal["suave", "lofi", "motivado"] = "suave"  # la que genera el motor: suave, lofi o motivado


class Cierre(_Base):
    texto: str = "Ejercicio resuelto paso a paso"
    voz: str = "Ejercicio resuelto paso a paso. Nos vemos en el próximo."
    emoji: str = ""  # tu logo: va en la cabecera y en el cierre; vacío = el engranaje dibujado


class EstiloSubtitulos(_Base):
    fuente: str = "Montserrat Black"
    tamano: int = Field(default=84, ge=30, le=160)
    color: str = "#FFFFFF"
    color_activo: str = "#FFC72C"
    color_borde: str = "#000000"  # el contorno; en los temas de papel claro va el color del fondo
    borde: float = Field(default=7, ge=0, le=20)
    sombra: float = Field(default=3, ge=0, le=20)
    posicion_y: float = Field(default=0.74, ge=0.3, le=0.9)  # fracción del alto (validador exige <= 0.74)
    mayusculas: bool = True
    max_palabras: int = Field(default=3, ge=1, le=8)
    max_caracteres: int = Field(default=16, ge=6, le=40)
    resaltar: bool = True  # pintar la palabra que suena (False = todo del mismo color)

    _hex = field_validator("color", "color_activo", "color_borde")(
        classmethod(lambda cls, v: _validar_hex(v))
    )


class Publico(_Base):
    """La materia, el nivel y la dificultad de siempre; vacío = que los deduzca la IA."""

    materia: str = ""
    nivel: str = ""
    dificultad: str = ""


class Marca(_Base):
    nombre: str = "Tu Profe Industrial"
    usuario: str = "@tuprofeindustrial"
    tema: str = "consola_pasos"  # estilo visual por defecto (ver ./tpi temas)
    publico: Publico = Publico()  # su materia, nivel y dificultad de siempre
    # Colores, materias y subtítulos del tema "pizarra_nocturna" (el estilo original del motor)
    colores: Colores = Colores()
    materias: ColoresMateria = ColoresMateria()
    voz: Voz = Voz()
    cama: Cama = Cama()
    cierre: Cierre = Cierre()
    subtitulos: EstiloSubtitulos = EstiloSubtitulos()

    def sticker_del_cierre(self, del_guion: str | None = None) -> str | None:
        """El sticker del cierre: el que pide el guion manda; si no pide, va el de la marca."""
        return del_guion or self.cierre.emoji or None


def ajustes_dir() -> Path:
    """Carpeta con todo lo que personaliza el usuario (Git la ignora: actualizar nunca choca)."""
    return raiz_proyecto() / "mis_ajustes"


def _leer_yaml(ruta: Path) -> dict:
    try:
        datos = yaml.safe_load(ruta.read_text(encoding="utf-8")) or {}
    except yaml.YAMLError as e:
        raise ErrorMotor(f"{ruta.name} tiene un error de formato: {e}") from e
    if not isinstance(datos, dict):
        raise ErrorMotor(f"{ruta.name} no tiene el formato esperado (clave: valor).")
    return datos


def _fusionar(base: dict, extra: dict) -> dict:
    """Mezcla ``extra`` sobre ``base`` (las sub-secciones se mezclan, no se reemplazan)."""
    salida = dict(base)
    for clave, valor in extra.items():
        if isinstance(valor, dict) and isinstance(salida.get(clave), dict):
            salida[clave] = _fusionar(salida[clave], valor)
        else:
            salida[clave] = valor
    return salida


def cargar_marca(ruta: Path | None = None) -> Marca:
    """Lee ``marca.yaml`` y, encima, ``mis_ajustes/marca.yaml`` (lo que cambias en el panel).
    Lo que falte se completa con valores por defecto."""
    rutas = [ruta] if ruta else [raiz_proyecto() / "marca.yaml", ajustes_dir() / "marca.yaml"]
    datos: dict = {}
    for r in rutas:
        if r.exists():
            datos = _fusionar(datos, _leer_yaml(r))
    try:
        return Marca.model_validate(datos)
    except ValidationError as e:
        detalle = "; ".join(f"{'.'.join(map(str, err['loc']))}: {err['msg']}" for err in e.errors())
        raise ErrorMotor(f"marca.yaml tiene valores no válidos → {detalle}") from e


def guardar_ajustes_marca(cambios: dict) -> Path:
    """Guarda cambios de marca en ``mis_ajustes/marca.yaml`` (nunca toca ``marca.yaml``)."""
    destino = ajustes_dir() / "marca.yaml"
    actuales = _leer_yaml(destino) if destino.exists() else {}
    nuevos = _fusionar(actuales, cambios)
    repo = raiz_proyecto() / "marca.yaml"
    base = _leer_yaml(repo) if repo.exists() else {}
    try:  # validar antes de guardar: un valor malo no debe dejar el archivo dañado
        Marca.model_validate(_fusionar(base, nuevos))
    except ValidationError as e:
        detalle = "; ".join(f"{'.'.join(map(str, err['loc']))}: {err['msg']}" for err in e.errors())
        raise ErrorMotor(f"Ese ajuste no es válido → {detalle}") from e
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_text(yaml.safe_dump(nuevos, allow_unicode=True, sort_keys=False), encoding="utf-8")
    return destino
