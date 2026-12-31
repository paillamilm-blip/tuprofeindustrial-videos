"""Compositor multicapa en FFmpeg: B-roll fotorrealista, Blender 3D, Manim transparente y avatar."""

from __future__ import annotations

import shutil
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from . import entorno
from .errores import ErrorMotor
from .postproduccion import Calidad, _carpeta_fuentes, _codificacion, _ejecutar

EXTENSIONES_IMAGEN = {".png", ".jpg", ".jpeg", ".webp"}


@dataclass
class PlanComposicion:
    comando: list[str]
    filtro_complejo: str
    salida: Path


def resolver_recurso(ruta: str, subcarpeta: str) -> Path:
    """Resuelve un archivo dentro de ``assets/<subcarpeta>/``, raíz del proyecto o ruta absoluta."""
    p = Path(ruta).expanduser()
    if p.is_absolute():
        return p
    en_assets = entorno.raiz_proyecto() / "assets" / subcarpeta / p
    if en_assets.exists():
        return en_assets
    return entorno.raiz_proyecto() / p


def filtro_broll_vertical(ancho: int = 1080, alto: int = 1920, fps: int = 30) -> str:
    """Auto-recorta y escala B-roll a 1080×1920 @ 30 fps sin deformar aspecto."""
    return (
        f"scale={ancho}:{alto}:force_original_aspect_ratio=increase,"
        f"crop={ancho}:{alto},fps={fps},setsar=1"
    )


def coordenadas_avatar(posicion: str, ancho: int = 1080, alto: int = 1920, escala: float = 0.28) -> tuple[int, int, int]:
    """Calcula (ancho_px, x, y) en zona segura sin tapar ecuaciones centrales ni 25 % inferior."""
    w_av = max(120, int(round(ancho * max(0.15, min(0.48, escala)))))
    margen_x = 36
    # Zona superior segura: debajo del 15 % superior (y >= 0.16*alto) y sobre banda central (0.36*alto)
    y_sup = int(round(alto * 0.16))
    if posicion == "esquina_sup_izq":
        return w_av, margen_x, y_sup
    if posicion == "pantalla_dividida":
        return int(round(ancho * 0.44)), margen_x, int(round(alto * 0.20))
    # esquina_sup_der (por defecto)
    return w_av, ancho - w_av - margen_x, y_sup


def construir_plan_composicion(
    video_manim: Path,
    salida: Path,
    calidad: Calidad,
    ffmpeg: str,
    fondo_3d: Path | None = None,
    broll: Any | None = None,
    avatar: Any | None = None,
    clips_3d: list[dict[str, Any]] | None = None,
    ass: Path | None = None,
    cama: Path | None = None,
    volumen_cama: float = 0.18,
    outro: float = 0.0,
    sfx: Path | None = None,
) -> PlanComposicion:
    """Construye el comando FFmpeg con ``filter_complex`` para capas híbridas 9:16."""
    ancho, alto, fps = calidad.ancho, calidad.alto, calidad.fps
    entradas: list[str] = [ffmpeg, "-hide_banner", "-loglevel", "error", "-y"]
    cadenas: list[str] = []
    idx_actual = 0

    # 0: Manim (siempre presente con audio Charon)
    entradas.extend(["-i", str(video_manim.resolve())])
    idx_manim = idx_actual
    idx_actual += 1

    stream_video = f"[{idx_manim}:v]"

    # Fondo externo (Blender 3D o B-roll)
    if fondo_3d is not None:
        entradas.extend(["-stream_loop", "-1", "-i", str(fondo_3d.resolve())])
        idx_fondo = idx_actual
        idx_actual += 1
        cadenas.append(f"[{idx_fondo}:v]{filtro_broll_vertical(ancho, alto, fps)}[base]")
        cadenas.append(f"[{idx_manim}:v]scale={ancho}:{alto}:flags=lanczos[manim_ov]")
        cadenas.append("[base][manim_ov]overlay=0:0:shortest=1[v_base]")
        stream_video = "[v_base]"
    elif broll is not None:
        ruta_broll = resolver_recurso(broll.archivo, "broll")
        if not ruta_broll.exists():
            raise ErrorMotor(f"No encuentro el B-roll «{ruta_broll}».", ayuda="Guárdalo en assets/broll/.")
        if ruta_broll.suffix.lower() in EXTENSIONES_IMAGEN:
            entradas.extend(["-loop", "1", "-i", str(ruta_broll.resolve())])
        else:
            entradas.extend(["-stream_loop", "-1", "-i", str(ruta_broll.resolve())])
        idx_broll = idx_actual
        idx_actual += 1
        cadenas.append(f"[{idx_broll}:v]{filtro_broll_vertical(ancho, alto, fps)}[broll_v]")
        if getattr(broll, "modo", "fondo") == "gancho":
            dur = max(0.5, float(getattr(broll, "duracion", 2.0)))
            cadenas.append(
                f"[broll_v]trim=duration={dur},setpts=PTS-STARTPTS[broll_cut];"
                f"[{idx_manim}:v]scale={ancho}:{alto}:flags=lanczos,setpts=PTS-STARTPTS[manim_full];"
                f"[manim_full]trim=start={dur},setpts=PTS-STARTPTS[manim_tail];"
                f"[broll_cut][manim_tail]concat=n=2:v=1:a=0[v_base]"
            )
        else:
            cadenas.append(f"[{idx_manim}:v]scale={ancho}:{alto}:flags=lanczos[manim_ov]")
            cadenas.append("[broll_v][manim_ov]overlay=0:0:shortest=1[v_base]")
        stream_video = "[v_base]"

    # Clips 3D por escena (encajados en su recuadro y ventana temporal)
    for i, clip in enumerate(clips_3d or []):
        ruta_c = Path(str(clip["video"]))
        entradas.extend(["-stream_loop", "-1", "-i", str(ruta_c.resolve())])
        idx_c = idx_actual
        idx_actual += 1
        cw, ch = int(clip["w"]), int(clip["h"])
        cx, cy = int(clip["x"]), int(clip["y"])
        t0, t1 = float(clip["inicio"]), float(clip["fin"])
        etq_c = f"c3d_{i}"
        etq_out = f"v_c3d_{i}"
        cadenas.append(
            f"[{idx_c}:v]scale={cw}:{ch}:force_original_aspect_ratio=increase,"
            f"crop={cw}:{ch},fps={fps},setsar=1[{etq_c}]"
        )
        cadenas.append(
            f"{stream_video}[{etq_c}]overlay={cx}:{cy}:enable='between(t,{t0:.3f},{t1:.3f})':shortest=1[{etq_out}]"
        )
        stream_video = f"[{etq_out}]"

    # Avatar con canal alfa en esquina segura
    if avatar is not None:
        ruta_av = resolver_recurso(avatar.archivo, "avatar")
        if not ruta_av.exists():
            raise ErrorMotor(f"No encuentro el avatar «{ruta_av}».", ayuda="Guárdalo en assets/avatar/.")
        entradas.extend(["-i", str(ruta_av.resolve())])
        idx_av = idx_actual
        idx_actual += 1
        w_av, pos_x, pos_y = coordenadas_avatar(
            getattr(avatar, "posicion", "esquina_sup_der"),
            ancho=ancho,
            alto=alto,
            escala=float(getattr(avatar, "escala", 0.28)),
        )
        cadenas.append(f"[{idx_av}:v]scale={w_av}:-1:flags=lanczos[av_scaled]")
        cadenas.append(f"{stream_video}[av_scaled]overlay={pos_x}:{pos_y}:eof_action=pass[v_av]")
        stream_video = "[v_av]"

    # Subtítulos ASS opcionales
    if ass is not None:
        fuentes = _carpeta_fuentes(ass.parent)
        cadenas.append(f"{stream_video}ass={ass.name}:fontsdir={fuentes}[v_out]")
        stream_video = "[v_out]"

    if outro and cama:
        cadenas.append(f"{stream_video}tpad=stop_mode=clone:stop_duration={outro}[v_pad]")
        stream_video = "[v_pad]"

    # Audio: Charon del video Manim + cama con ducking a -20 dB + SFX por evento + normalización -14 LUFS
    tiene_sfx = sfx is not None and sfx.exists()
    tiene_mezcla_audio = cama is not None or tiene_sfx
    if tiene_mezcla_audio:
        formato = "aformat=sample_rates=48000:channel_layouts=stereo"
        pad = f",apad=pad_dur={outro}" if (outro and cama is not None) else ""
        mix_ins = ["[voz]"]
        if cama is not None:
            idx_cama = idx_actual
            idx_actual += 1
            entradas.extend(["-stream_loop", "-1", "-i", str(cama.resolve())])
            cadenas.append(f"[{idx_manim}:a]{formato}{pad},asplit=2[voz][llave]")
            cadenas.append(f"[{idx_cama}:a]{formato},volume={volumen_cama}[cama0]")
            cadenas.append(
                "[cama0][llave]sidechaincompress=threshold=0.12:ratio=2.5:attack=25:release=380:makeup=1[cama]"
            )
            mix_ins.append("[cama]")
        else:
            cadenas.append(f"[{idx_manim}:a]{formato}[voz]")

        if tiene_sfx:
            idx_sfx = idx_actual
            idx_actual += 1
            entradas.extend(["-i", str(sfx.resolve())])
            cadenas.append(f"[{idx_sfx}:a]{formato},volume=0.55[sfx]")
            mix_ins.append("[sfx]")

        cadenas.append(
            f"{''.join(mix_ins)}amix=inputs={len(mix_ins)}:duration=first:dropout_transition=0:normalize=0[mezcla]"
        )
        cadenas.append("[mezcla]loudnorm=I=-14:TP=-1.5:LRA=11[a_out]")
        map_args = ["-map", stream_video, "-map", "[a_out]"]
    else:
        map_args = ["-map", stream_video, "-map", f"{idx_manim}:a?"]

    filtro_complejo = ";".join(cadenas)
    if filtro_complejo:
        entradas.extend(["-filter_complex", filtro_complejo])
    entradas.extend(map_args)
    entradas.extend(_codificacion(ffmpeg, calidad, con_cama=tiene_mezcla_audio))
    entradas.append(str(salida.resolve()))
    return PlanComposicion(comando=entradas, filtro_complejo=filtro_complejo, salida=salida)


def componer_capas(
    video_manim: Path,
    salida: Path,
    calidad: Calidad,
    fondo_3d: Path | None = None,
    broll: Any | None = None,
    avatar: Any | None = None,
    clips_3d: list[dict[str, Any]] | None = None,
    ass: Path | None = None,
    cama: Path | None = None,
    volumen_cama: float = 0.18,
    outro: float = 0.0,
    sfx: Path | None = None,
) -> Path:
    """Ejecuta la composición híbrida multicapa en FFmpeg."""
    ffmpeg = entorno.ffmpeg_con_libass() if ass is not None else entorno.ffmpeg_cualquiera()
    if ffmpeg is None:
        raise ErrorMotor(
            "FFmpeg no está disponible para componer las capas híbridas.",
            ayuda="Instala FFmpeg (en Mac: brew install ffmpeg-full).",
        )
    plan = construir_plan_composicion(
        video_manim=video_manim,
        salida=salida,
        calidad=calidad,
        ffmpeg=ffmpeg,
        fondo_3d=fondo_3d,
        broll=broll,
        avatar=avatar,
        clips_3d=clips_3d,
        ass=ass,
        cama=cama,
        volumen_cama=volumen_cama,
        outro=outro,
        sfx=sfx,
    )
    cwd = ass.parent if ass is not None else salida.parent
    _ejecutar(plan.comando, cwd=cwd, que="componer capas híbridas")
    return salida


def exportar_a_publicar(video: Path, carpeta_publicar: Path | None = None) -> Path | None:
    """Copia el video compuesto a Publicar/ si se indica una carpeta de destino."""
    if carpeta_publicar is None:
        return None
    carpeta_publicar.mkdir(parents=True, exist_ok=True)
    destino = carpeta_publicar / video.name
    shutil.copy2(video, destino)
    return destino
