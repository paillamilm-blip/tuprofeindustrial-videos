"""Postproducción con FFmpeg: quemar subtítulos, normalizar volumen y dejar el MP4 listo
para TikTok / Reels / Shorts (H.264 + AAC, yuv420p, faststart, −14 LUFS)."""

from __future__ import annotations

import functools
import re
import shutil
import subprocess
from pathlib import Path

from . import entorno
from .config import Calidad
from .errores import ErrorMotor

_RUTA_SEGURA = re.compile(r"^[A-Za-z0-9._/-]+$")


@functools.cache
def _codec_video(ffmpeg: str) -> list[str]:
    salida = subprocess.run([ffmpeg, "-hide_banner", "-encoders"], capture_output=True, text=True).stdout
    if " libx264 " in salida:
        return ["-c:v", "libx264"]
    if " h264_videotoolbox " in salida:  # codificador por hardware de Mac
        return ["-c:v", "h264_videotoolbox", "-b:v", "10M"]
    return ["-c:v", "mpeg4", "-q:v", "2"]


def _codificacion(ffmpeg: str, calidad: Calidad, con_cama: bool = False) -> list[str]:
    video = _codec_video(ffmpeg)
    if video[1] == "libx264":
        video += ["-preset", calidad.preset, "-crf", str(calidad.crf)]
    audio = [] if con_cama else ["-af", "loudnorm=I=-14:TP=-1.5:LRA=11"]
    return [
        *video,
        "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
        *audio,  # con mezcla compleja el loudnorm -14 LUFS va dentro del filter_complex
        "-movflags", "+faststart",
    ]  # fmt: skip


def _argumentos_cama(
    cama: Path | None,
    volumen: float,
    outro: float = 0.0,
    sfx: Path | None = None,
) -> list[str]:
    """Mezcla con ducking automático a -20 dB bajo la voz, SFX por evento y normalización final a -14 LUFS."""
    if cama is None and sfx is None:
        return []
    formato = "aformat=sample_rates=48000:channel_layouts=stereo"
    entradas: list[str] = []
    idx = 1
    partes: list[str] = []
    mix_ins = ["[voz]"]

    if cama is not None:
        entradas.extend(["-stream_loop", "-1", "-i", str(cama.resolve())])
        idx_cama = idx
        idx += 1
        # Ducking estricto: durante la narración la cama baja a ~-20 dB respecto a la voz y vuelve suave en pausas
        partes.append(f"[0:a]{formato}{f',apad=pad_dur={outro}' if outro else ''},asplit=2[voz][llave]")
        partes.append(f"[{idx_cama}:a]{formato},volume={volumen}[cama0]")
        partes.append(
            "[cama0][llave]sidechaincompress=threshold=0.12:ratio=2.5:attack=25:release=380:makeup=1[cama]"
        )
        mix_ins.append("[cama]")
    else:
        partes.append(f"[0:a]{formato}[voz]")

    if sfx is not None and sfx.exists():
        entradas.extend(["-i", str(sfx.resolve())])
        idx_sfx = idx
        idx += 1
        partes.append(f"[{idx_sfx}:a]{formato},volume=0.55[sfx]")
        mix_ins.append("[sfx]")

    partes.append(
        f"{''.join(mix_ins)}amix=inputs={len(mix_ins)}:duration=first:dropout_transition=0:normalize=0[mezcla]"
    )
    partes.append("[mezcla]loudnorm=I=-14:TP=-1.5:LRA=11[aout]")
    return [
        *entradas,
        "-filter_complex", ";".join(partes),
        "-map", "0:v", "-map", "[aout]",
    ]  # fmt: skip


def _ejecutar(comando: list[str], cwd: Path, que: str) -> None:
    proceso = subprocess.run(comando, cwd=cwd, capture_output=True, text=True)
    if proceso.returncode != 0:
        detalle = "\n".join(proceso.stderr.strip().splitlines()[-6:])
        raise ErrorMotor(f"FFmpeg falló al {que}:\n{detalle}", ayuda="Revisa ./tpi doctor")


def _carpeta_fuentes(desde: Path) -> str:
    """Carpeta de fuentes para el filtro ``ass`` de FFmpeg, usable desde ``desde``.

    Preferimos la ruta absoluta del repo: una relativa con ``../`` que se sale del repo (o que cruza
    un symlink como /tmp → /private/tmp) no la resuelve libass y sustituye la fuente por la del
    sistema en silencio. Si la absoluta trae caracteres que rompen el filtro, copiamos las fuentes
    junto al video y usamos esa copia local.
    """
    absoluta = entorno.FUENTES_DIR.as_posix()
    if _RUTA_SEGURA.match(absoluta):
        return absoluta
    copia = desde / ".fuentes"
    if not copia.exists():
        shutil.copytree(entorno.FUENTES_DIR, copia)
    return ".fuentes"


_ASS_SONDA = """[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: CapCut,Montserrat Black,84,&H00FFFFFF,&H00FFFFFF,&H00000000,&H78000000,0,0,0,0,100,100,1,0,1,6.0,2.0,5,80,80,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
Dialogue: 0,0:00:00.00,0:00:01.00,CapCut,,0,0,0,,PRUEBA
"""


def fuente_subtitulos_ok() -> tuple[bool, str]:
    """Sonda: quema un fotograma desde fuera del repo y confirma que libass usa la fuente incluida
    (y no la del sistema). Detecta la sustitución silenciosa antes de renderizar minutos."""
    import tempfile

    ffmpeg = entorno.ffmpeg_con_libass()
    if ffmpeg is None:
        return False, "FFmpeg con libass no disponible"
    with tempfile.TemporaryDirectory() as tmp:
        carpeta = Path(tmp)
        (carpeta / "sonda.ass").write_text(_ASS_SONDA, encoding="utf-8")
        fuentes = _carpeta_fuentes(carpeta)
        proceso = subprocess.run(
            [
                ffmpeg, "-hide_banner", "-loglevel", "debug",
                "-f", "lavfi", "-i", "color=c=black:s=200x200:d=1",
                "-vf", f"ass=sonda.ass:fontsdir={fuentes}",
                "-frames:v", "1", "-y", str(carpeta / "sonda.png"),
            ],
            cwd=carpeta, capture_output=True, text=True,
        )
        seleccion = [l for l in proceso.stderr.splitlines() if "fontselect" in l]
        if any("Montserrat" in l for l in seleccion):
            return True, "Montserrat Black (libass la carga)"
        sustituta = seleccion[0].split("->")[-1].strip() if seleccion else "sin respuesta"
        return False, f"libass sustituyó la fuente por: {sustituta}"


def _cadena_resplandor(ancho: int, alto: int) -> str:
    """El halo de los temas neón: recorta lo brillante, lo desenfoca y lo devuelve sumado.

    Se hace en RGB porque ``screen`` sobre los planos de color de YUV tiñe todo el fondo.
    El desenfoque va a un tercio del tamaño: el halo no se beneficia del detalle fino
    y así el paso entero cuesta segundos, no minutos.
    """
    recorte = "if(gt(clipval,150),clipval,0)"
    return (
        "format=gbrp,split=2[base][brillo];"
        f"[brillo]scale={ancho // 3}:{alto // 3},"
        f"lutrgb=r='{recorte}':g='{recorte}':b='{recorte}',"
        f"gblur=sigma=9,scale={ancho}:{alto}[halo];"
        "[base][halo]blend=all_mode=screen:all_opacity=0.75"
    )  # fmt: skip


def quemar_subtitulos(
    video: Path, ass: Path, salida: Path, calidad: Calidad, resplandor: bool = False,
    cama: Path | None = None, volumen_cama: float = 0.18, outro: float = 0.0,
    sfx: Path | None = None,
) -> Path:
    ffmpeg = entorno.ffmpeg_con_libass()
    if ffmpeg is None:
        raise ErrorMotor(
            "Tu FFmpeg no puede dibujar subtítulos (le falta libass).",
            ayuda="En Mac instala la versión completa: brew install ffmpeg-full   (luego: ./tpi doctor)",
        )
    carpeta = ass.parent
    fuentes = _carpeta_fuentes(carpeta)
    filtro = f"ass={ass.name}:fontsdir={fuentes}"
    if resplandor:
        ancho, alto = resolucion(video)
        # el resplandor va antes: los subtítulos se dibujan encima y quedan nítidos
        filtro = f"{_cadena_resplandor(ancho, alto)},{filtro}"
    if outro and cama:  # el último cuadro se queda quieto mientras suena el outro musical
        filtro = f"tpad=stop_mode=clone:stop_duration={outro},{filtro}"
    tiene_mezcla = cama is not None or (sfx is not None and sfx.exists())
    extra = _argumentos_cama(cama, volumen_cama, outro, sfx=sfx) if tiene_mezcla else []
    _ejecutar(
        [
            ffmpeg, "-hide_banner", "-loglevel", "error", "-y",
            "-i", str(video.resolve()),
            *extra,  # la entrada de la cama/sfx va antes de cualquier filtro de salida (-vf)
            "-vf", filtro,
            *_codificacion(ffmpeg, calidad, con_cama=tiene_mezcla),
            str(salida.resolve()),
        ],
        cwd=carpeta,
        que="quemar los subtítulos",
    )  # fmt: skip
    return salida


def recodificar(
    video: Path, salida: Path, calidad: Calidad, resplandor: bool = False,
    cama: Path | None = None, volumen_cama: float = 0.18, outro: float = 0.0,
    sfx: Path | None = None,
) -> Path:
    """Sin subtítulos: solo normaliza volumen (-14 LUFS) y deja el formato listo para redes."""
    ffmpeg = entorno.ffmpeg_cualquiera()
    if ffmpeg is None:  # sin FFmpeg el video de Manim igual sirve
        shutil.copyfile(video, salida)
        return salida
    argumentos = ["-hide_banner", "-loglevel", "error", "-y", "-i", str(video.resolve())]
    tiene_mezcla = cama is not None or (sfx is not None and sfx.exists())
    if tiene_mezcla:  # la entrada de la cama/sfx va antes de cualquier filtro de salida (-vf)
        argumentos += _argumentos_cama(cama, volumen_cama, outro, sfx=sfx)
    filtros = [f"tpad=stop_mode=clone:stop_duration={outro}"] if (outro and cama) else []
    if resplandor:
        ancho, alto = resolucion(video)
        filtros.append(_cadena_resplandor(ancho, alto))
    if filtros:
        argumentos += ["-vf", ",".join(filtros)]
    _ejecutar(
        [ffmpeg, *argumentos, *_codificacion(ffmpeg, calidad, con_cama=tiene_mezcla), str(salida.resolve())],
        cwd=salida.parent,
        que="preparar el video final",
    )  # fmt: skip
    return salida


def duracion(video: Path) -> float:
    import av

    with av.open(str(video)) as contenedor:
        return float(contenedor.duration or 0) / 1_000_000


def extraer_cuadro(video: Path, segundos: float, destino: Path, ancho: int | None = None) -> Path:
    """Guarda como imagen (PNG o JPG) el cuadro del video en ``segundos``."""
    import av
    from PIL import Image

    objetivo = max(0.0, segundos)
    try:
        with av.open(str(video)) as contenedor:
            flujo = contenedor.streams.video[0]
            contenedor.seek(int(objetivo / flujo.time_base), stream=flujo, backward=True)
            cuadro = None
            for cuadro in contenedor.decode(flujo):
                if cuadro.time is not None and cuadro.time >= objetivo - 1e-3:
                    break
            if cuadro is None:
                raise ErrorMotor(f"No pude leer un cuadro de {video.name}.")
            imagen = cuadro.to_image()
    except av.error.FFmpegError as e:
        raise ErrorMotor(f"No pude abrir el video {video.name}.") from e
    if ancho and imagen.width != ancho:
        imagen = imagen.resize((ancho, round(imagen.height * ancho / imagen.width)), Image.LANCZOS)
    destino.parent.mkdir(parents=True, exist_ok=True)
    if destino.suffix.lower() in (".jpg", ".jpeg"):
        imagen.convert("RGB").save(destino, quality=88)
    else:
        imagen.save(destino)
    return destino


def crear_hoja_contactos(
    video: Path,
    destino: Path,
    duracion_s: float | None = None,
    cuadros: int = 9,
    ancho_celda: int = 360,
) -> Path | None:
    """Genera una hoja de contactos 3×3 (Prueba del Mudo) a partir del MP4 final."""
    import tempfile
    from PIL import Image

    if not video.exists() or cuadros <= 0:
        return None
    total = float(duracion_s) if duracion_s is not None else duracion(video)
    if total <= 0.1:
        return None
    inicio = min(0.6, total * 0.05)
    fin = max(inicio + 0.1, total - 0.6)
    if cuadros == 1:
        tiempos = [total / 2.0]
    else:
        paso = (fin - inicio) / (cuadros - 1)
        tiempos = [inicio + i * paso for i in range(cuadros)]

    cols = 3
    rows = (cuadros + cols - 1) // cols
    imagenes: list[Image.Image] = []
    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = Path(tmp)
        for idx, seg in enumerate(tiempos):
            p_cuadro = tmp_dir / f"c_{idx:02d}.jpg"
            extraer_cuadro(video, seg, p_cuadro, ancho=ancho_celda)
            with Image.open(p_cuadro) as im:
                imagenes.append(im.convert("RGB"))
    if not imagenes:
        return None
    w, h = imagenes[0].size
    mosaico = Image.new("RGB", (w * cols, h * rows), (15, 23, 42))
    for idx, im in enumerate(imagenes[: cols * rows]):
        mosaico.paste(im, ((idx % cols) * w, (idx // cols) * h))
    destino.parent.mkdir(parents=True, exist_ok=True)
    mosaico.save(destino, quality=88)
    return destino


def resolucion(video: Path) -> tuple[int, int]:
    import av

    with av.open(str(video)) as contenedor:
        flujo = contenedor.streams.video[0]
        return int(flujo.width), int(flujo.height)


def hornear_portada(video: Path, portada: Path, calidad: Calidad, segundos: float = 0.25) -> Path:
    """Deja la portada como cuadro 0 del video (Lección 25).

    Las plataformas toman el primer cuadro al compartir: si el video arranca en negro, la
    miniatura sale descuidada. Se antepone un tramo corto de la portada y se pega con el video ya
    terminado con ``-c copy`` (sin recodificar ni desincronizar). Si algo falla, el video queda igual.
    """
    ffmpeg = entorno.ffmpeg_cualquiera()
    if ffmpeg is None or not video.exists() or not portada.exists():
        return video
    ancho, alto = resolucion(video)
    carpeta = video.parent
    trozo = carpeta / ".portada_cuadro0.mp4"
    lista = carpeta / ".portada_lista.txt"
    unido = carpeta / ".portada_unido.mp4"
    try:
        _ejecutar(
            [
                ffmpeg, "-hide_banner", "-loglevel", "error", "-y",
                "-loop", "1", "-framerate", str(calidad.fps), "-t", str(segundos), "-i", str(portada.resolve()),
                "-f", "lavfi", "-t", str(segundos), "-i", "anullsrc=channel_layout=stereo:sample_rate=48000",
                "-vf", f"scale={ancho}:{alto}:force_original_aspect_ratio=increase,crop={ancho}:{alto},setsar=1",
                "-r", str(calidad.fps),
                *_codificacion(ffmpeg, calidad, con_cama=True),  # sin loudnorm: sobre silencio da NaN
                str(trozo.resolve()),
            ],
            cwd=carpeta,
            que="preparar el cuadro de portada",
        )
        lista.write_text(f"file '{trozo.resolve()}'\nfile '{video.resolve()}'\n", encoding="utf-8")
        _ejecutar(
            [
                ffmpeg, "-hide_banner", "-loglevel", "error", "-y",
                "-f", "concat", "-safe", "0", "-i", str(lista.resolve()),
                "-c", "copy", "-movflags", "+faststart", str(unido.resolve()),
            ],
            cwd=carpeta,
            que="hornear la portada en el cuadro 0",
        )
        if unido.exists() and duracion(unido) > duracion(video) + 0.01:
            unido.replace(video)
    except ErrorMotor:
        return video  # sin cuadro horneado, pero el video queda intacto
    finally:
        for sobra in (trozo, lista, unido):
            sobra.unlink(missing_ok=True)
    return video


def _duracion_stream(video: Path, tipo: str) -> float:
    ffmpeg = entorno.ffmpeg_cualquiera()
    if ffmpeg is None:
        return 0.0
    ffprobe = str(Path(ffmpeg).with_name("ffprobe"))
    salida = subprocess.run(
        [ffprobe, "-v", "error", "-select_streams", f"{tipo}:0", "-show_entries", "stream=duration",
         "-of", "csv=p=0", str(video)], capture_output=True, text=True,
    ).stdout.strip()  # fmt: skip
    try:
        return float(salida.split(",")[0])
    except ValueError:
        return 0.0


def emparejar_audio(video: Path) -> Path:
    """Rellena el audio con silencio hasta el largo del video (Lección 24: deriva < 0,5 s).

    El último cuadro suele quedarse quieto unos décimos mientras la voz ya terminó; sin esto, los
    streams quedan desfasados en el reporte y algunas plataformas recortan el cierre.
    """
    if not video.exists():
        return video
    largo_video = _duracion_stream(video, "v")
    largo_audio = _duracion_stream(video, "a")
    if largo_video <= 0 or largo_audio <= 0 or largo_video - largo_audio <= 0.05:
        return video
    ffmpeg = entorno.ffmpeg_cualquiera()
    if ffmpeg is None:
        return video
    arreglado = video.with_name(".audio_emparejado.mp4")
    try:
        _ejecutar(
            [
                ffmpeg, "-hide_banner", "-loglevel", "error", "-y",
                "-i", str(video.resolve()),
                "-c:v", "copy", "-af", "apad", "-t", f"{largo_video:.3f}",
                "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart",
                str(arreglado.resolve()),
            ],
            cwd=video.parent,
            que="emparejar el audio con el video",
        )
        if arreglado.exists():
            arreglado.replace(video)
    except ErrorMotor:
        arreglado.unlink(missing_ok=True)
    return video


def fijar_titulo(video: Path, titulo: str) -> Path:
    """Guarda el título legible en la metadata del MP4 sin re-codificar."""
    limpio = " ".join(str(titulo or "").splitlines()).strip()
    if not limpio or not video.exists():
        return video
    ffmpeg = entorno.ffmpeg_cualquiera()
    if ffmpeg is None:
        return video
    etiquetado = video.with_name(".titulo_mp4.mp4")
    try:
        _ejecutar(
            [
                ffmpeg, "-hide_banner", "-loglevel", "error", "-y",
                "-i", str(video.resolve()),
                "-c", "copy", "-movflags", "+faststart",
                "-metadata", f"title={limpio}",
                str(etiquetado.resolve()),
            ],
            cwd=video.parent,
            que="guardar el título en la metadata del video",
        )
        if etiquetado.exists():
            etiquetado.replace(video)
    except ErrorMotor:
        etiquetado.unlink(missing_ok=True)
    return video
