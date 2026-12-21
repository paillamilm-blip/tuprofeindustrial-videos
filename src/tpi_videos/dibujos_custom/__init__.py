"""Escenas visuales modulares y sistemas acoplados en vivo para ``tipo: escena_custom``."""

from __future__ import annotations

import importlib
import re
from typing import Any

_NOMBRE_VALIDO = re.compile(r"^[a-zA-Z_][a-zA-Z0-9_]*$")


def cargar_custom(modulo: str, params: dict[str, Any], col: Any, ancho: float, alto: float, papel: Any):
    """Importa ``tpi_videos.dibujos_custom.<modulo>`` y ejecuta su ``construir(...)``."""
    nombre = (modulo or "").strip()
    if not _NOMBRE_VALIDO.match(nombre):
        raise ValueError(f"Nombre de módulo custom inválido: {modulo!r}")
    mod = importlib.import_module(f"tpi_videos.dibujos_custom.{nombre}")
    construir = getattr(mod, "construir", None)
    if not callable(construir):
        raise ValueError(f"El módulo custom «{nombre}» no expone la función construir(params, col, ancho, alto, papel)")
    return construir(dict(params or {}), col, ancho, alto, papel)
