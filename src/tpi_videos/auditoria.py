"""Auditoría visual y técnica post-render contra las Lecciones Aprendidas aplicables."""

from __future__ import annotations

import json
import subprocess
import tempfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image

from .entorno import raiz_proyecto


@dataclass
class HallazgoAuditoria:
    leccion: str
    nivel: str  # "error" | "aviso"
    mensaje: str


@dataclass
class ResultadoAuditoria:
    video: Path
    ok: bool
    resolucion: tuple[int, int]
    fps: float
    duracion_video: float
    duracion_audio: float
    desfase: float
    cuadros_revisados: int
    hallazgos: list[HallazgoAuditoria] = field(default_factory=list)


def _fondo_esquinas(arr: np.ndarray) -> np.ndarray:
    """Color mediano de las 4 esquinas del lienzo para distinguir fondo vs contenido."""
    h, w, _ = arr.shape
    m = 16
    muestras = np.concatenate(
        [
            arr[:m, :m].reshape(-1, 3),
            arr[:m, w - m :].reshape(-1, 3),
            arr[h - m :, :m].reshape(-1, 3),
            arr[h - m :, w - m :].reshape(-1, 3),
        ],
        axis=0,
    )
    return np.median(muestras, axis=0)


def revisar_bordes_imagen(ruta: Path, *, umbral_diff: float = 42.0, franja_lat: int = 24) -> list[str]:
    """Detecta contenido (texto/gráfico) pegado o desbordado en los bordes laterales (Lección 71/3)."""
    im = Image.open(ruta).convert("RGB")
    arr = np.asarray(im, dtype=np.float32)
    h, w, _ = arr.shape
    fondo = _fondo_esquinas(arr)
    dist = np.max(np.abs(arr - fondo), axis=2)

    alertas: list[str] = []
    # Ignorar bandas de fondo decorativo suave; buscar píxeles de alto contraste en bordes extremos
    izq = float(np.mean(dist[int(h * 0.12) : int(h * 0.88), :franja_lat] > umbral_diff))
    der = float(np.mean(dist[int(h * 0.12) : int(h * 0.88), w - franja_lat :] > umbral_diff))
    if izq > 0.015:
        alertas.append(f"Contenido invadiendo borde izquierdo ({izq * 100:.1f}% de la franja).")
    if der > 0.015:
        alertas.append(f"Contenido invadiendo borde derecho ({der * 100:.1f}% de la franja).")
    return alertas


def _inspeccionar_streams(video: Path) -> tuple[tuple[int, int], float, float, float]:
    out = subprocess.check_output(
        [
            "ffprobe",
            "-v",
            "error",
            "-show_entries",
            "stream=codec_type,width,height,r_frame_rate,duration",
            "-of",
            "json",
            str(video),
        ],
        text=True,
    )
    streams = json.loads(out).get("streams", [])
    v = next((s for s in streams if s.get("codec_type") == "video"), {})
    a = next((s for s in streams if s.get("codec_type") == "audio"), {})
    w, h = int(v.get("width", 0)), int(v.get("height", 0))
    fps_str = str(v.get("r_frame_rate", "0/1"))
    num, den = (int(x) for x in fps_str.split("/")) if "/" in fps_str else (int(fps_str), 1)
    fps = round(num / max(den, 1), 2)
    vd = float(v.get("duration", 0.0))
    ad = float(a.get("duration", 0.0))
    return (w, h), fps, vd, ad


def _resolver_video(entrada: Path) -> Path:
    from .render import slug

    p = Path(entrada).expanduser()
    if p.is_file() and p.suffix.lower() == ".mp4":
        return p
    if p.is_dir():
        mp4s = sorted(p.glob("*.mp4"))
        if mp4s:
            return mp4s[0]
    if p.suffix.lower() in (".yaml", ".yml"):
        carpeta = raiz_proyecto() / "salida" / slug(p.stem)
        cand = carpeta / f"{carpeta.name}.mp4"
        if cand.exists():
            return cand
    raise FileNotFoundError(f"No encontré un MP4 para auditar en {entrada}")


def auditar_video(entrada: Path, muestras: int = 8) -> ResultadoAuditoria:
    """Audita un MP4 terminado y su portada/guion usando las lecciones aplicables."""
    video = _resolver_video(entrada)
    carpeta = video.parent
    hallazgos: list[HallazgoAuditoria] = []

    (w, h), fps, vd, ad = _inspeccionar_streams(video)
    desfase = round(abs(vd - ad), 3)

    # Lección 3 / Ficha 35: Resolución 9:16, 30 fps y audio en sincronía
    if (w, h) != (1080, 1920):
        hallazgos.append(HallazgoAuditoria("Lección 3", "error", f"Resolución {w}×{h} distinta de 1080×1920."))
    if abs(fps - 30.0) > 0.5:
        hallazgos.append(HallazgoAuditoria("Lección 3", "aviso", f"FPS {fps} distinto de 30 fps."))
    if ad <= 0.0:
        hallazgos.append(HallazgoAuditoria("Lección 1", "error", "El MP4 no tiene pista de audio."))
    elif desfase > 0.15:
        hallazgos.append(
            HallazgoAuditoria("Lección 32", "aviso", f"Desfase video/audio de {desfase:.3f} s (> 0.15 s).")
        )

    # Lección 71: Portada limpia sin desbordes laterales
    portada = carpeta / "portada.jpg"
    if portada.exists():
        for alerta in revisar_bordes_imagen(portada):
            hallazgos.append(HallazgoAuditoria("Lección 71", "error", f"Portada: {alerta}"))

    # Lección 3 / 27 / 72: Cuadros clave reales del MP4 dentro de márgenes laterales
    cuadros_ok = 0
    if vd > 0.5:
        with tempfile.TemporaryDirectory() as tmp:
            tiempos = [round(vd * (i + 0.5) / muestras, 2) for i in range(muestras)]
            for idx, t in enumerate(tiempos):
                frame_path = Path(tmp) / f"f_{idx:02d}.jpg"
                subprocess.run(
                    ["ffmpeg", "-y", "-v", "error", "-ss", str(t), "-i", str(video), "-vframes", "1", str(frame_path)],
                    check=False,
                )
                if frame_path.exists():
                    cuadros_ok += 1
                    for alerta in revisar_bordes_imagen(frame_path):
                        hallazgos.append(
                            HallazgoAuditoria("Lección 72", "aviso", f"Frame t={t:.1f}s: {alerta}")
                        )

    # Lecciones 70 y 72 sobre el guion YAML asociado (si existe)
    linea_path = carpeta / "linea_de_tiempo.json"
    if linea_path.exists():
        try:
            from .guion import cargar_guion
            from .publicar import guion_del_video
            from .revision import revisar

            linea = json.loads(linea_path.read_text(encoding="utf-8"))
            ruta_guion = guion_del_video(carpeta, linea)
            if ruta_guion is not None:
                guion = cargar_guion(ruta_guion)
                rev = revisar(guion)
                for av in rev.avisos:
                    if av.nivel == "advertencia":
                        hallazgos.append(
                            HallazgoAuditoria("Lección 70", "aviso", f"{av.donde}: {av.mensaje}")
                        )
                if guion.gancho.visual is not None and len(guion.gancho.texto) > 25 and guion.gancho.tex:
                    hallazgos.append(
                        HallazgoAuditoria(
                            "Lección 72",
                            "aviso",
                            "El gancho mezcla texto largo + fórmula + visual; puede aplastar el gráfico.",
                        )
                    )
        except Exception:
            pass

    tiene_errores = any(h.nivel == "error" for h in hallazgos)
    return ResultadoAuditoria(
        video=video,
        ok=not tiene_errores,
        resolucion=(w, h),
        fps=fps,
        duracion_video=round(vd, 3),
        duracion_audio=round(ad, 3),
        desfase=desfase,
        cuadros_revisados=cuadros_ok,
        hallazgos=hallazgos,
    )
