"""Auditoría visual y técnica post-render contra todas las Lecciones Aprendidas aplicables."""

from __future__ import annotations

import hashlib
import json
import re
import subprocess
import tempfile
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
from PIL import Image

from .entorno import raiz_proyecto

_HASHTAGS_PROHIBIDOS = {"#fyp", "#parati", "#viral", "#foryou", "#paratii", "#lentejas", "#foryoupage"}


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


def revisar_bordes_imagen(
    ruta: Path,
    *,
    umbral_diff: float = 42.0,
    franja_lat: int = 24,
    franja_sup: int = 48,
    franja_inf: int = 110,
) -> list[str]:
    """Detecta contenido invadiendo bordes laterales o zonas extremas superior/inferior 9:16."""
    im = Image.open(ruta).convert("RGB")
    arr = np.asarray(im, dtype=np.float32)
    h, w, _ = arr.shape
    fondo = _fondo_esquinas(arr)
    dist = np.max(np.abs(arr - fondo), axis=2)

    alertas: list[str] = []
    izq = float(np.mean(dist[int(h * 0.12) : int(h * 0.88), :franja_lat] > umbral_diff))
    der = float(np.mean(dist[int(h * 0.12) : int(h * 0.88), w - franja_lat :] > umbral_diff))
    sup = float(np.mean(dist[:franja_sup, int(w * 0.08) : int(w * 0.92)] > umbral_diff))
    inf = float(np.mean(dist[h - franja_inf :, int(w * 0.08) : int(w * 0.92)] > umbral_diff))
    if izq > 0.015:
        alertas.append(f"Contenido invadiendo borde izquierdo ({izq * 100:.1f}% de la franja).")
    if der > 0.015:
        alertas.append(f"Contenido invadiendo borde derecho ({der * 100:.1f}% de la franja).")
    if sup > 0.03:
        alertas.append(f"Contenido invadiendo margen superior 9:16 ({sup * 100:.1f}%).")
    if inf > 0.03:
        alertas.append(f"Contenido invadiendo zona inferior UI TikTok/Reels ({inf * 100:.1f}%).")
    return alertas


def es_cuadro_vacio_o_negro(ruta: Path) -> bool:
    """Detecta pantallazo negro o lienzo plano sin contenido (Lección 25)."""
    im = Image.open(ruta).convert("RGB")
    arr = np.asarray(im, dtype=np.float32)
    return float(np.std(arr)) < 4.5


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


def _volumen_medio_db(video: Path) -> float | None:
    try:
        proc = subprocess.run(
            ["ffmpeg", "-i", str(video), "-af", "volumedetect", "-f", "null", "/dev/null"],
            capture_output=True,
            text=True,
            check=False,
        )
        m = re.search(r"mean_volume:\s*(-?\d+(?:\.\d+)?)\s*dB", proc.stderr)
        return float(m.group(1)) if m else None
    except Exception:
        return None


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
    """Audita un MP4 terminado, portada, historias, kit y guion contra todas las lecciones aplicables."""
    video = _resolver_video(entrada)
    carpeta = video.parent
    hallazgos: list[HallazgoAuditoria] = []

    (w, h), fps, vd, ad = _inspeccionar_streams(video)
    desfase = round(abs(vd - ad), 3)

    # Lecciones 1, 3, 32: Resolución 9:16, 30 fps, audio audible y en sincronía
    if (w, h) != (1080, 1920):
        hallazgos.append(HallazgoAuditoria("Lección 3", "error", f"Resolución {w}×{h} distinta de 1080×1920."))
    if abs(fps - 30.0) > 0.5:
        hallazgos.append(HallazgoAuditoria("Lección 3", "aviso", f"FPS {fps} distinto de 30 fps."))
    if ad <= 0.0:
        hallazgos.append(HallazgoAuditoria("Lección 1", "error", "El MP4 no tiene pista de audio."))
    else:
        if desfase > 0.15:
            hallazgos.append(
                HallazgoAuditoria("Lección 32", "aviso", f"Desfase video/audio de {desfase:.3f} s (> 0.15 s).")
            )
        vol = _volumen_medio_db(video)
        if vol is not None and vol < -40.0:
            hallazgos.append(
                HallazgoAuditoria("Lección 1", "aviso", f"Audio muy bajo o mudo (mean_volume {vol:.1f} dB).")
            )

    # Lección 71: Portada limpia sin desbordes ni lienzo vacío
    portada = carpeta / "portada.jpg"
    if portada.exists():
        if es_cuadro_vacio_o_negro(portada):
            hallazgos.append(HallazgoAuditoria("Lección 71", "error", "Portada vacía o sin contraste."))
        for alerta in revisar_bordes_imagen(portada, franja_inf=48, umbral_diff=64.0):
            hallazgos.append(HallazgoAuditoria("Lección 71", "error", f"Portada: {alerta}"))

    # Lección 34: Historias sincronizadas y distintas entre sí (si existen)
    h1 = carpeta / "historia_01_encuesta.png"
    h2 = carpeta / "historia_02_clases.png"
    if h1.exists() and h2.exists():
        if hashlib.sha256(h1.read_bytes()).hexdigest() == hashlib.sha256(h2.read_bytes()).hexdigest():
            hallazgos.append(
                HallazgoAuditoria("Lección 34", "error", "historia_01_encuesta y historia_02_clases son idénticas.")
            )

    # Lección 25, 3, 27, 72: Cuadro 0 anti-pantallazo negro + N cuadros clave en zona segura 9:16
    cuadros_ok = 0
    if vd > 0.5:
        with tempfile.TemporaryDirectory() as tmp:
            tiempos = [0.0, *(round(vd * (i + 0.5) / muestras, 2) for i in range(muestras))]
            for idx, t in enumerate(tiempos):
                frame_path = Path(tmp) / f"f_{idx:02d}.jpg"
                subprocess.run(
                    ["ffmpeg", "-y", "-v", "error", "-ss", str(t), "-i", str(video), "-vframes", "1", str(frame_path)],
                    check=False,
                )
                if frame_path.exists():
                    cuadros_ok += 1
                    if idx == 0 and es_cuadro_vacio_o_negro(frame_path):
                        hallazgos.append(
                            HallazgoAuditoria("Lección 25", "error", "Cuadro 0 negro o vacío (sin portada/contenido).")
                        )
                    elif idx > 0 and es_cuadro_vacio_o_negro(frame_path):
                        hallazgos.append(
                            HallazgoAuditoria("Lección 25", "aviso", f"Frame t={t:.1f}s sin contenido visible.")
                        )
                    for alerta in revisar_bordes_imagen(frame_path):
                        hallazgos.append(
                            HallazgoAuditoria("Lección 27/72", "aviso", f"Frame t={t:.1f}s: {alerta}")
                        )
                    if idx > 0 and (vd * 0.16) <= t <= (vd * 0.84):
                        from .asesor_visual import medir_ocupacion_cuadro

                        oc = medir_ocupacion_cuadro(frame_path)
                        if oc.desaprovechado:
                            hallazgos.append(
                                HallazgoAuditoria("Espacio 9:16", "aviso", f"Frame t={t:.1f}s: {oc.detalle}")
                            )

    # Lección 22/30: Kit sin precios públicos ($) ni hashtags genéricos prohibidos
    pub_md = carpeta / "publicacion.md"
    if pub_md.exists():
        txt_pub = pub_md.read_text(encoding="utf-8")
        if re.search(r"\$\s*\d", txt_pub) or "Valor:" in txt_pub:
            hallazgos.append(
                HallazgoAuditoria("Lección 22", "error", "publicacion.md expone precio público ($) o «Valor:».")
            )
        encontrados = {h.lower() for h in re.findall(r"#\w+", txt_pub)} & _HASHTAGS_PROHIBIDOS
        if encontrados:
            hallazgos.append(
                HallazgoAuditoria(
                    "Lección 22", "aviso", f"publicacion.md incluye hashtags genéricos prohibidos: {sorted(encontrados)}"
                )
            )

    # Lecciones 69, 70, 72 sobre el guion YAML asociado (si existe)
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
                if re.match(r"pareja[1-5]\b", ruta_guion.stem) and guion.camara != "quieta":
                    hallazgos.append(
                        HallazgoAuditoria("Lección 40", "error", "Parejas 1–5 deben mantener camara: quieta.")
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
