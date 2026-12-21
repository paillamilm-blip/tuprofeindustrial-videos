"""Bitácora de métricas a 48 h por pareja/video (`salida/bitacora_metricas.csv`)."""

from __future__ import annotations

import csv
import json
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path

from .entorno import raiz_proyecto

COLUMNAS_BITACORA = (
    "fecha",
    "pareja",
    "tema",
    "duracion_real",
    "gancho",
    "retencion_inicial",
    "skip_rate",
    "tiempo_promedio",
    "completado",
    "guardados",
    "compartidos",
)


@dataclass
class RegistroMetrica:
    pareja: str
    tema: str
    duracion_real: float
    gancho: str
    retencion_inicial: float
    skip_rate: float
    tiempo_promedio: float
    completado: float
    guardados: int
    compartidos: int
    fecha: str = ""

    def __post_init__(self) -> None:
        if not self.fecha:
            self.fecha = datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")


def ruta_bitacora_defecto() -> Path:
    return raiz_proyecto() / "salida" / "bitacora_metricas.csv"


def _ruta_json_par(ruta_csv: Path) -> Path:
    return ruta_csv.with_suffix(".json")


def leer_metricas(ruta: Path | None = None) -> list[RegistroMetrica]:
    destino = Path(ruta) if ruta is not None else ruta_bitacora_defecto()
    if not destino.exists():
        return []
    registros: list[RegistroMetrica] = []
    with destino.open("r", encoding="utf-8", newline="") as f:
        for fila in csv.DictReader(f):
            registros.append(
                RegistroMetrica(
                    fecha=fila["fecha"],
                    pareja=fila["pareja"],
                    tema=fila["tema"],
                    duracion_real=float(fila["duracion_real"]),
                    gancho=fila["gancho"],
                    retencion_inicial=float(fila["retencion_inicial"]),
                    skip_rate=float(fila["skip_rate"]),
                    tiempo_promedio=float(fila["tiempo_promedio"]),
                    completado=float(fila["completado"]),
                    guardados=int(fila["guardados"]),
                    compartidos=int(fila["compartidos"]),
                )
            )
    return registros


def registrar_metrica(registro: RegistroMetrica, ruta: Path | None = None) -> Path:
    destino = Path(ruta) if ruta is not None else ruta_bitacora_defecto()
    destino.parent.mkdir(parents=True, exist_ok=True)
    existentes = leer_metricas(destino)
    todos = [*existentes, registro]

    with destino.open("w", encoding="utf-8", newline="") as f:
        escritor = csv.DictWriter(f, fieldnames=list(COLUMNAS_BITACORA))
        escritor.writeheader()
        for item in todos:
            escritor.writerow(asdict(item))

    _ruta_json_par(destino).write_text(
        json.dumps([asdict(item) for item in todos], ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return destino


def resumen_metricas(ruta: Path | None = None) -> dict[str, float | int]:
    registros = leer_metricas(ruta)
    if not registros:
        return {
            "total": 0,
            "promedio_retencion_inicial": 0.0,
            "promedio_skip_rate": 0.0,
            "promedio_completado": 0.0,
            "total_guardados": 0,
            "total_compartidos": 0,
        }
    n = len(registros)
    return {
        "total": n,
        "promedio_retencion_inicial": round(sum(r.retencion_inicial for r in registros) / n, 2),
        "promedio_skip_rate": round(sum(r.skip_rate for r in registros) / n, 2),
        "promedio_completado": round(sum(r.completado for r in registros) / n, 2),
        "total_guardados": sum(r.guardados for r in registros),
        "total_compartidos": sum(r.compartidos for r in registros),
    }


def importar_metricas_desde_json(ruta_json: Path, ruta_bitacora: Path | None = None) -> int:
    """Importa registros exportados desde la Grilla Web a ``bitacora_metricas.csv``."""
    bruto = json.loads(Path(ruta_json).read_text(encoding="utf-8"))
    items = bruto if isinstance(bruto, list) else bruto.get("registros", [bruto])
    count = 0
    for it in items:
        if not isinstance(it, dict) or not it.get("tema"):
            continue
        registrar_metrica(
            RegistroMetrica(
                pareja=str(it.get("pareja") or "WEB"),
                tema=str(it["tema"]),
                duracion_real=float(it.get("duracion_real", 0.0)),
                gancho=str(it.get("gancho") or ""),
                retencion_inicial=float(it.get("retencion_inicial", 0.0)),
                skip_rate=float(it.get("skip_rate", 0.0)),
                tiempo_promedio=float(it.get("tiempo_promedio", 0.0)),
                completado=float(it.get("completado", 0.0)),
                guardados=int(it.get("guardados", 0)),
                compartidos=int(it.get("compartidos", 0)),
                fecha=str(it.get("fecha") or ""),
            ),
            ruta=ruta_bitacora,
        )
        count += 1
    return count
