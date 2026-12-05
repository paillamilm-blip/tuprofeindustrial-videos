"""Rastro de moldes ya usados: para no repetir la misma forma dos veces seguidas.

Vive en ``mis_ajustes/historial_moldes.json`` (Git lo ignora) y también mira los videos que ya
salieron en ``salida/*/linea_de_tiempo.json``. No bloquea: solo le da memoria al experto.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any

from .config import ajustes_dir
from .entorno import raiz_proyecto

ARCHIVO = "historial_moldes.json"
MAX_ENTRADAS = 60


@dataclass(frozen=True)
class Rastro:
    """Lo reciente que el experto debe tener a la vista antes de elegir."""

    entradas: tuple[dict[str, Any], ...] = ()
    moldes: tuple[str, ...] = ()
    titulos: tuple[str, ...] = ()
    huellas: frozenset[str] = field(default_factory=frozenset)

    def ya_hecho(self, huella: str) -> bool:
        """¿Este mismo contenido ya produjo una pareja? Se avisa, no se bloquea."""
        return bool(huella) and huella in self.huellas


def huella_contenido(contenido: str) -> str:
    """Una huella corta y estable: texto normalizado o los bytes si es una foto o un PDF."""
    datos: bytes
    try:
        ruta = Path(contenido).expanduser()
        es_archivo = len(contenido) < 4096 and ruta.is_file()
    except OSError:
        es_archivo = False
    if es_archivo:
        datos = ruta.read_bytes()
    else:
        datos = " ".join(contenido.split()).casefold().encode("utf-8")
    return hashlib.sha256(datos).hexdigest()[:16]


def _ruta_historial() -> Path:
    return ajustes_dir() / ARCHIVO


def _leer_json(ruta: Path) -> dict[str, Any]:
    try:
        datos = json.loads(ruta.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return datos if isinstance(datos, dict) else {}


def _entradas(ruta: Path) -> list[dict[str, Any]]:
    parejas = _leer_json(ruta).get("parejas")
    if not isinstance(parejas, list):
        return []
    return [entrada for entrada in parejas if isinstance(entrada, dict)]


def _moldes_de_salida(salida: Path, limite: int) -> list[tuple[str, str]]:
    """Los últimos videos ya renderizados, del más nuevo al más viejo."""
    if not salida.exists():
        return []
    filas: list[tuple[float, str, str]] = []
    try:
        carpetas = list(salida.iterdir())
    except OSError:
        return []
    for carpeta in carpetas:
        archivo = carpeta / "linea_de_tiempo.json"
        try:
            if not carpeta.is_dir() or not archivo.is_file():
                continue
            datos = json.loads(archivo.read_text(encoding="utf-8"))
            molde = str(datos.get("molde") or "").strip()
            if not molde:
                continue
            filas.append((archivo.stat().st_mtime, molde, str(datos.get("titulo") or "").strip()))
        except (OSError, ValueError, AttributeError):
            continue
    filas.sort(key=lambda fila: fila[0], reverse=True)
    return [(molde, titulo) for _, molde, titulo in filas[:limite]]


def leer_rastro(
    *,
    ruta: Path | None = None,
    salida: Path | None = None,
    limite: int = 8,
) -> Rastro:
    """Junta el historial propio y los videos ya hechos; lo más nuevo primero y sin repetidos."""
    historial = ruta or _ruta_historial()
    carpeta_salida = salida or raiz_proyecto() / "salida"

    entradas = tuple(reversed(_entradas(historial)[-MAX_ENTRADAS:]))
    recientes = _moldes_de_salida(carpeta_salida, limite)

    moldes: list[str] = []
    titulos: list[str] = []
    for entrada in entradas:
        molde = str(entrada.get("molde") or "").strip()
        titulo = str(entrada.get("titulo") or "").strip()
        if molde and molde not in moldes:
            moldes.append(molde)
        if titulo and titulo not in titulos:
            titulos.append(titulo)
    for molde, titulo in recientes:
        if molde and molde not in moldes:
            moldes.append(molde)
        if titulo and titulo not in titulos:
            titulos.append(titulo)

    huellas = frozenset(
        str(entrada.get("huella") or "").strip()
        for entrada in entradas
        if str(entrada.get("huella") or "").strip()
    )
    return Rastro(
        entradas=entradas,
        moldes=tuple(moldes[:limite]),
        titulos=tuple(titulos[:limite]),
        huellas=huellas,
    )


def registrar_pareja(
    forma: Any,
    guiones: list[Any],
    contenido: str,
    *,
    ruta: Path | None = None,
) -> Path:
    """Deja una entrada legible después de escribir los dos guiones (haya render o no)."""
    destino = ruta or _ruta_historial()
    destino.parent.mkdir(parents=True, exist_ok=True)
    datos = _leer_json(destino)
    parejas = datos.get("parejas")
    if not isinstance(parejas, list):
        parejas = []

    entrada = {
        "fecha": datetime.now().isoformat(timespec="seconds"),
        "huella": huella_contenido(contenido),
        "molde": str(getattr(forma, "molde", "") or ""),
        "materia": str(getattr(forma, "materia", "") or ""),
        "nivel": str(getattr(forma, "nivel", "") or ""),
        "titulo": str(getattr(forma, "titulo", "") or ""),
        "idea_central": str(getattr(forma, "idea_central", "") or ""),
        "confianza": int(getattr(forma, "confianza", 0) or 0),
        "candidatos": [str(molde) for molde in (getattr(forma, "candidatos", []) or [])],
        "alternativa": str(getattr(forma, "alternativa", "") or ""),
        "alerta": str(getattr(forma, "alerta", "") or ""),
        "guiones": [str(getattr(guion, "ruta", "") or "") for guion in guiones],
    }
    parejas.append(entrada)
    datos["parejas"] = parejas[-MAX_ENTRADAS:]
    temporal = destino.with_suffix(".tmp")
    temporal.write_text(json.dumps(datos, ensure_ascii=False, indent=2), encoding="utf-8")
    temporal.replace(destino)
    return destino
