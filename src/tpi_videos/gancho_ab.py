"""Test A/B automático de ganchos con 1 solo render base (FFmpeg trim + concat 9:16)."""

from __future__ import annotations

import json
import subprocess
from dataclasses import dataclass
from pathlib import Path

from . import entorno
from .compositor import EXTENSIONES_IMAGEN, filtro_broll_vertical, resolver_recurso
from .errores import ErrorMotor
from .guion import cargar_guion
from .postproduccion import Calidad, _codificacion, _ejecutar


@dataclass
class ResultadoAB:
    variante_a: Path
    variante_b: Path
    t_corte: float
    angulo_b: str
    comando: list[str]


def tiempo_corte_gancho(carpeta: Path, defecto: float = 3.0) -> float:
    """Lee ``linea_de_tiempo.json`` y devuelve el segundo exacto donde termina el bloque ``gancho``."""
    ruta_linea = carpeta / "linea_de_tiempo.json"
    if not ruta_linea.exists():
        return defecto
    try:
        datos = json.loads(ruta_linea.read_text(encoding="utf-8"))
        for bloque in datos.get("bloques", []):
            if str(bloque.get("tipo", "")).lower() == "gancho" or str(bloque.get("seccion", "")).lower() == "gancho":
                fin = float(bloque.get("fin", 0.0))
                if fin > 0.3:
                    return round(fin, 3)
    except Exception:
        pass
    return defecto


def construir_plan_ab(
    video_base: Path,
    clip_gancho_b: Path,
    t_corte: float,
    salida_b: Path,
    calidad: Calidad,
    ffmpeg: str,
    *,
    broll_mudo: bool = False,
) -> list[str]:
    """Arma el comando FFmpeg que pega un gancho B sobre el cuerpo [t_corte:] del render base."""
    ancho, alto, fps = calidad.ancho, calidad.alto, calidad.fps
    entradas: list[str] = [ffmpeg, "-hide_banner", "-loglevel", "error", "-y"]
    entradas.extend(["-i", str(video_base.resolve())])

    es_img = clip_gancho_b.suffix.lower() in EXTENSIONES_IMAGEN
    if es_img:
        entradas.extend(["-loop", "1", "-t", f"{t_corte:.3f}", "-i", str(clip_gancho_b.resolve())])
    else:
        entradas.extend(["-i", str(clip_gancho_b.resolve())])

    # Video B recortado a t_corte + cuerpo del video base desde t_corte
    if broll_mudo or es_img:
        filtro = (
            f"[1:v]{filtro_broll_vertical(ancho, alto, fps)},trim=duration={t_corte:.3f},setpts=PTS-STARTPTS[vb];"
            f"[0:v]scale={ancho}:{alto}:flags=lanczos,fps={fps},trim=start={t_corte:.3f},setpts=PTS-STARTPTS[vtail];"
            "[vb][vtail]concat=n=2:v=1:a=0[v_out]"
        )
        map_audio = ["-map", "0:a?"]
    else:
        filtro = (
            f"[1:v]{filtro_broll_vertical(ancho, alto, fps)},trim=duration={t_corte:.3f},setpts=PTS-STARTPTS[vb];"
            f"[1:a]atrim=duration={t_corte:.3f},asetpts=PTS-STARTPTS[ab];"
            f"[0:v]scale={ancho}:{alto}:flags=lanczos,fps={fps},trim=start={t_corte:.3f},setpts=PTS-STARTPTS[vtail];"
            f"[0:a]atrim=start={t_corte:.3f},asetpts=PTS-STARTPTS[atail];"
            "[vb][ab][vtail][atail]concat=n=2:v=1:a=1[v_out][a_out]"
        )
        map_audio = ["-map", "[a_out]"]

    entradas.extend(["-filter_complex", filtro, "-map", "[v_out]", *map_audio])
    entradas.extend(_codificacion(ffmpeg, calidad, con_cama=True))
    entradas.append(str(salida_b.resolve()))
    return entradas


def generar_ab_ganchos(
    ruta_guion: Path,
    *,
    angulo: str = "fenomeno",
    broll_archivo: str | None = None,
    usar_ia: bool = True,
    calidad: str = "borrador",
    carpeta_salida: Path | None = None,
) -> ResultadoAB:
    """Reutiliza (o crea una vez) el render base y genera la Variante B con otro gancho 0-3 s."""
    from .asesor_gancho import asesorar_gancho
    from .render import CALIDADES, crear_clip_gancho, crear_video, slug

    guion = cargar_guion(ruta_guion)
    nombre = slug(ruta_guion.stem)
    carpeta = (carpeta_salida or entorno.raiz_proyecto() / "salida") / nombre
    carpeta.mkdir(parents=True, exist_ok=True)
    video_base = carpeta / (f"{nombre}.mp4" if calidad == "final" else f"{nombre}_{calidad}.mp4")

    if not video_base.exists():
        res_base = crear_video(ruta_guion, calidad=calidad, carpeta_salida=carpeta_salida)
        video_base = res_base.video

    t_corte = tiempo_corte_gancho(carpeta, defecto=3.0)
    ffmpeg = entorno.ffmpeg_cualquiera()
    if ffmpeg is None:
        raise ErrorMotor("FFmpeg es obligatorio para generar la Variante B.", ayuda="Instala FFmpeg.")

    broll_mudo = False
    if broll_archivo:
        clip_b = resolver_recurso(broll_archivo, "broll")
        if not clip_b.exists():
            raise ErrorMotor(f"No encuentro el B-roll «{clip_b}».")
        broll_mudo = True
    else:
        asesor = asesorar_gancho(ruta_guion, usar_ia=usar_ia, renderizar_preview=False)
        elegida = next((v for v in asesor.variantes if v.angulo == angulo), asesor.variantes[0])
        guion_b = guion.model_copy(deep=True)
        guion_b.gancho.texto = elegida.texto
        guion_b.gancho.voz = elegida.voz
        if elegida.tex:
            guion_b.gancho.tex = elegida.tex
        if elegida.arranque in ("golpe_tachado", "pantalla_dividida", "accion_inmediata"):
            guion_b.arranque = elegida.arranque  # type: ignore[assignment]
        clip_b = carpeta / f"gancho_b_{angulo}.mp4"
        crear_clip_gancho(guion_b, calidad=calidad, salida=clip_b)

    salida_b = carpeta / f"{nombre}_AB_B_{angulo}.mp4"
    cmd = construir_plan_ab(
        video_base=video_base,
        clip_gancho_b=clip_b,
        t_corte=t_corte,
        salida_b=salida_b,
        calidad=CALIDADES[calidad],
        ffmpeg=ffmpeg,
        broll_mudo=broll_mudo,
    )
    _ejecutar(cmd, cwd=carpeta, que=f"componer variante A/B ({angulo})")
    return ResultadoAB(
        variante_a=video_base,
        variante_b=salida_b,
        t_corte=t_corte,
        angulo_b=angulo,
        comando=cmd,
    )
