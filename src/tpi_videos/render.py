"""Pipeline completo: guion → Manim (animación + voz) → subtítulos → MP4 final."""

from __future__ import annotations

import json
import re
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

from . import entorno
from .config import CALIDADES, Marca, cargar_marca
from .didactica import componer_tema, decisiones_para_registro
from .errores import ErrorMotor
from .guion import Guion, cargar_guion, sin_tildes
from .temas import BANDA_PANEL_POR_DEFECTO, Tema, cargar_tema, heredar_acento, resolver_tema

# progreso(etapa, avance 0–1, detalle): para barras de progreso (panel y --progreso-json)
Progreso = Callable[[str, float, str], None]


@dataclass
class ResultadoVideo:
    video: Path
    carpeta: Path
    duracion: float
    segundos_proceso: float
    srt: Path | None = None
    fuentes_tiempo: set[str] = field(default_factory=set)
    tema: str = ""  # nombre visible del estilo usado
    lectura: float = 0.0  # s que el piso de lectura esperó: silencio pedido, no contenido de más
    portada: Path | None = None  # portada.jpg junto al video (None si no se pudo sacar el fotograma)


# La portada automática se toma entre estos segundos: ahí el gancho ya está escrito y su dibujo, armado.
PORTADA_DESDE, PORTADA_HASTA = 2.0, 4.0
NOMBRE_PORTADA = "portada.jpg"


def momento_de_portada(linea: dict, duracion_video: float) -> float:
    """El segundo del fotograma de portada: el final del gancho, acotado a 2–4 s y dentro del video."""
    bloques = linea.get("bloques") or []
    gancho = next((b for b in bloques if b.get("seccion") == "gancho"), bloques[0] if bloques else None)
    fin_gancho = float(gancho["inicio"]) + float(gancho["duracion"]) - 0.15 if gancho else PORTADA_HASTA
    momento = min(max(fin_gancho, PORTADA_DESDE), PORTADA_HASTA)
    if duracion_video > 0:  # un video más corto que 2 s (no debería pasar): su último cuadro útil
        momento = min(momento, max(0.0, duracion_video - 0.1))
    return round(momento, 2)


def crear_miniatura(carpeta: Path, linea: dict, duracion_video: float) -> Path | None:
    """Saca ``portada.jpg`` (resolución completa, sin subtítulos encima) en la carpeta del video.

    Nunca hace fallar el render: si el fotograma no se puede leer, avisa y devuelve None.
    """
    from .postproduccion import extraer_cuadro
    from .publicar import _video_sin_subtitulos

    try:
        fuente = _video_sin_subtitulos(carpeta, linea)
        return extraer_cuadro(fuente, momento_de_portada(linea, duracion_video), carpeta / NOMBRE_PORTADA)
    except (ErrorMotor, OSError, KeyError, TypeError, ValueError) as e:
        import sys

        print(f"⚠️  No pude sacar la portada del video: {e}", file=sys.stderr)
        return None


def slug(texto: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", sin_tildes(texto.lower())).strip("-") or "video"


def verificar_voz(proveedor: str | None, voz: str | None) -> None:
    """La voz de Gemini necesita la clave: sin ella el video se caía recién en la primera frase, después
    de varios minutos animando, y el aviso hablaba de «redactar»."""
    if voz == "silencio" or proveedor != "gemini":
        return
    from .ia import obtener_clave

    if obtener_clave() is None:
        raise ErrorMotor(
            "La voz de Gemini necesita tu clave de Gemini, y no la encuentro.",
            ayuda="Guárdala con ./tpi clave, o crea este video con la otra voz: --voz edge",
        )


def verificar_requisitos(subtitulos: bool) -> None:
    """Falla rápido (antes de renderizar minutos) si falta algo esencial."""
    entorno.preparar()
    latex, dvisvgm = entorno.latex_disponible()
    if not latex or not dvisvgm:
        falta = "LaTeX" if not latex else "dvisvgm (parte de LaTeX)"
        raise ErrorMotor(
            f"Falta {falta}, que se usa para dibujar las fórmulas.",
            ayuda="Ejecuta ./scripts/instalar_mac.sh y luego ./tpi doctor",
        )
    if subtitulos and entorno.ffmpeg_con_libass() is None:
        raise ErrorMotor(
            "Para los subtítulos necesitas FFmpeg con libass.",
            ayuda="En Mac: brew install ffmpeg-full   (o crea el video sin subtítulos: --sin-subtitulos)",
        )


# El intermedio va directo a FFmpeg (subtítulos, volumen y el MP4 final). Comprimirlo de más pierde
# detalle antes de la pasada final; de menos cuesta tiempo y disco sin que se note en el video.
CRF_INTERMEDIO = {"borrador": "20", "final": "16"}


def _opciones_del_intermedio(calidad: str, tema: Tema) -> dict[str, str]:
    opciones = {"crf": CRF_INTERMEDIO.get(calidad, "18")}
    # El estilo de siempre conserva su codificador (sin preset); los demás, el rápido.
    if not tema.usar_marca:
        opciones["preset"] = "veryfast"
    return opciones


def renderizar_manim(
    guion: Guion,
    marca: Marca,
    tema: Tema,
    calidad: str,
    proveedor: str,
    voz: str,
    velocidad: str,
    carpeta: Path,
    progreso: Callable[[int, int, str], None] | None = None,
    solo_gancho: bool = False,
    piso: float | None = None,
    tono: str = "+0Hz",
    didactica: list[dict] | None = None,
    tema_clave: str | None = None,
    transparente: bool = False,
) -> tuple[Path, dict]:
    entorno.preparar()
    entorno.exigir_fuentes()
    from manim import tempconfig

    from .escena import OpcionesEscena, VideoEjercicio
    from .revision import PISO_LECTURA
    from .tex import plantilla_tex

    cal = CALIDADES[calidad]
    linea = carpeta / "linea_de_tiempo.json"
    configuracion = {
        "pixel_width": cal.ancho,
        "pixel_height": cal.alto,
        "frame_rate": cal.fps,
        "frame_width": 9.0,
        "frame_height": 16.0,
        "media_dir": str(carpeta / "manim"),
        "output_file": "animacion",
        "disable_caching": True,  # obligatorio con manim-voiceover
        "background_color": tema.colores.fondo,
        "transparent": transparente,
        **({"movie_file_extension": ".mov"} if transparente else {}),
        "tex_template": plantilla_tex(negrita=tema.formulas_negrita),
        "verbosity": "ERROR",
        "progress_bar": "none" if progreso else "display",
        # Intermedio de alta calidad (se recodifica al final). "veryfast" lo hace ~2× más rápido con fondos
        # con detalle (foto, hoja); el estilo original conserva su configuración.
        "video_encoder_options": _opciones_del_intermedio(calidad, tema),
    }
    with tempconfig(configuracion):
        escena = VideoEjercicio(
            guion=guion,
            marca=marca,
            tema=tema,
            opciones=OpcionesEscena(
                proveedor,
                voz,
                velocidad,
                linea,
                progreso=progreso,
                solo_gancho=solo_gancho,
                piso_lectura=PISO_LECTURA if piso is None else piso,
                tono=tono,
                didactica=didactica,
                tema_clave=tema_clave,
            ),
        )
        escena.render()
        video = Path(escena.renderer.file_writer.final_file_path)
    return video, json.loads(linea.read_text(encoding="utf-8"))


def subtitulos_de(tema: Tema, *, es_3d: bool = False):
    estilo = tema.subtitulos
    if es_3d:
        from .zonas_3d import PALETA_REF, SUBTITULO_POS_Y_3D

        estilo = estilo.model_copy(
            update={
                "posicion_y": SUBTITULO_POS_Y_3D,
                "color": PALETA_REF.blanco,
                "color_activo": PALETA_REF.amarillo,
            }
        )
    if tema.gramatica.panel:
        banda = tema.layout.banda_panel or BANDA_PANEL_POR_DEFECTO
        return estilo.model_copy(update={"posicion_y": max(0.3, estilo.posicion_y - banda / 16.0)})
    return estilo


def crear_video(
    ruta_guion: str | Path,
    calidad: str = "final",
    proveedor: str | None = None,
    voz: str | None = None,
    velocidad: str | None = None,
    tono: str | None = None,
    subtitulos: bool = True,
    sincronizar: str = "auto",
    modelo_whisper: str = "base",
    carpeta_salida: Path | None = None,
    tema: str | None = None,
    progreso: Progreso | None = None,
    piso: float | None = None,
    musica: str | None = None,
) -> ResultadoVideo:
    """Crea el video. Estilo: ``tema`` o ``tema:`` del guion > el de su categoría > ``tema:`` de marca.yaml."""
    from .postproduccion import duracion, quemar_subtitulos, recodificar
    from .subtitulos import agrupar, escribir_ass, escribir_srt, palabras_de_bloques

    def avisar(etapa: str, avance: float, detalle: str = "") -> None:
        if progreso:
            progreso(etapa, round(min(max(avance, 0.0), 1.0), 3), detalle)

    inicio = time.time()
    if calidad not in CALIDADES:
        raise ErrorMotor(f"Calidad «{calidad}» no existe.", ayuda=f"Opciones: {', '.join(CALIDADES)}")
    guion = cargar_guion(ruta_guion)
    from .regla_gancho import contar_palabras_gancho, validar_gancho_visual

    check_gancho = validar_gancho_visual(guion.gancho.texto)
    if not check_gancho.ok:
        ayuda = (
            f"Propuesta recortada ({contar_palabras_gancho(check_gancho.propuesta)} palabras): «{check_gancho.propuesta}»"
            if check_gancho.propuesta
            else "Escribe un gancho visual de entre 3 y 7 palabras."
        )
        raise ErrorMotor(check_gancho.motivo, ayuda=ayuda)
    marca = cargar_marca()
    tema_usado = resolver_tema(tema, guion, marca)
    # Una sola composición: el tema del estilo (con el color que el guion pide prestado a su pareja de
    # Instagram, §7.A) + las herramientas de este guion. La usan la escena, los subtítulos y la
    # recodificación; el tema cargado desde el archivo no se modifica.
    estilo_base = heredar_acento(cargar_tema(tema_usado, marca), guion, tema_usado)
    estilo_video = componer_tema(estilo_base, guion)
    didactica = decisiones_para_registro(guion, estilo_base)
    verificar_requisitos(subtitulos)
    avisar("preparando", 0.02, estilo_video.nombre)

    proveedor = proveedor or marca.voz.proveedor
    voz = voz or guion.voz or marca.voz.nombre
    velocidad = velocidad or guion.velocidad or marca.voz.velocidad
    tono = tono or marca.voz.tono
    verificar_voz(proveedor, voz)
    nombre = slug(Path(ruta_guion).stem)
    carpeta = (carpeta_salida or entorno.raiz_proyecto() / "salida") / nombre
    carpeta.mkdir(parents=True, exist_ok=True)
    cama = None
    # La pista propia del estilo manda: se prepara después del render, cuando ya se sabe la duración.
    pista_tema = (estilo_video.musica.archivo or "").strip()
    usa_pista_tema = bool(pista_tema) and musica is None and guion.musica is None
    if musica == "sin":
        pass  # sin música de fondo en este video
    elif (marca.cama.activa or musica) and not usa_pista_tema:
        if marca.cama.archivo and not musica:
            cama = Path(marca.cama.archivo).expanduser()
            if not cama.is_absolute():
                cama = entorno.raiz_proyecto() / cama
        else:
            from . import musica as musica_

            cama = musica_.bucle_cama(carpeta / "cama.wav", estilo=musica or marca.cama.estilo)

    def por_bloque(actual: int, total: int, seccion: str) -> None:
        avisar("animacion", 0.04 + 0.8 * (actual - 1) / max(total, 1), seccion)

    usa_blender = getattr(guion, "motor", "manim") == "blender"
    broll_cfg = getattr(guion, "broll", None)
    avatar_cfg = getattr(guion, "avatar", None)
    usa_fondo_broll = broll_cfg is not None and getattr(broll_cfg, "modo", "fondo") == "fondo"
    fondo_3d: Path | None = None
    if usa_blender:
        from . import render_3d

        cal_obj = CALIDADES[calidad]
        script_3d = guion.escena_3d or "tuerca_hexagonal_3d.py"
        fondo_3d = carpeta / "fondo_3d.mp4"
        avisar("animacion", 0.03, "renderizando 3D en Blender")
        render_3d.renderizar_blender(
            script_3d,
            fondo_3d,
            ancho=cal_obj.ancho,
            alto=cal_obj.alto,
            fps=cal_obj.fps,
            modelo_blend=getattr(guion, "modelo_blend", None),
        )

    video_manim, linea = renderizar_manim(
        guion, marca, estilo_video, calidad, proveedor, voz, velocidad, carpeta,
        progreso=por_bloque if progreso else None, piso=piso, tono=tono, didactica=didactica,
        tema_clave=tema_usado, transparente=usa_blender or usa_fondo_broll,
    )  # fmt: skip
    volumen_cama = marca.cama.volumen
    outro = 0.0
    if usa_pista_tema:
        from . import musica as musica_

        pista = Path(pista_tema).expanduser()
        if not pista.is_absolute():
            pista = entorno.raiz_proyecto() / pista
        if pista.exists():
            cama = musica_.preparar_pista(pista, carpeta / "cama.wav", duracion(video_manim))
            if estilo_video.musica.volumen is not None:
                volumen_cama = estilo_video.musica.volumen
        else:
            # Nunca romper el render por una pista que falta: se avisa y suena la cama de la marca.
            import sys

            print(
                f"⚠️  No encuentro la música del estilo «{estilo_video.nombre}» ({pista}); "
                "uso la cama de la marca.",
                file=sys.stderr,
            )
            cama = musica_.bucle_cama(carpeta / "cama.wav", estilo=musica or marca.cama.estilo)
    if guion.musica and musica != "sin":
        # Pista propia: se recorta al largo exacto del video, se empareja el volumen y entra/sale suave
        from . import musica as musica_

        pista = Path(guion.musica.archivo).expanduser()
        if not pista.is_absolute():
            pista = entorno.raiz_proyecto() / pista
        if not pista.exists():
            raise ErrorMotor(f"No encuentro la música «{pista}».", ayuda="Revisa musica.archivo en el guion.")
        outro = guion.musica.outro
        cama = musica_.preparar_pista(
            pista, carpeta / "cama.wav", duracion(video_manim) + outro, guion.musica.inicio, outro=outro
        )
        if guion.musica.volumen is not None:
            volumen_cama = guion.musica.volumen
    final = carpeta / (f"{nombre}.mp4" if calidad == "final" else f"{nombre}_{calidad}.mp4")
    # Para «Mis videos» del panel (rehacer con otro estilo) y para el kit de publicación
    linea |= {
        "guion": str(Path(ruta_guion).resolve()),
        "calidad": calidad,
        "intermedio": str(video_manim),
        # La clave (no el nombre visible) es lo único que permite recargar los colores después
        "tema_clave": tema_usado,
        "materia": guion.materia,
        "molde": guion.molde or "",
    }
    entorno.escribir_atomico(carpeta / "linea_de_tiempo.json", json.dumps(linea, ensure_ascii=False, indent=2))
    resultado = ResultadoVideo(
        video=final, carpeta=carpeta, duracion=0.0, segundos_proceso=0.0, tema=estilo_video.nombre
    )

    usa_compositor = usa_blender or broll_cfg is not None or avatar_cfg is not None
    if subtitulos:
        avisar("subtitulos", 0.86, "sincronizando palabras")
        palabras, resultado.fuentes_tiempo = palabras_de_bloques(
            linea["bloques"], sincronizar, modelo_whisper
        )
        estilo = subtitulos_de(estilo_video, es_3d=(guion.motor == "blender"))
        ass = escribir_ass(
            agrupar(palabras, estilo.max_palabras, estilo.max_caracteres), carpeta / "subtitulos.ass", estilo
        )
        resultado.srt = escribir_srt(palabras, carpeta / f"{nombre}.srt")
        avisar("video final", 0.9, "uniendo animación, voz y subtítulos")
        if usa_compositor:
            from .compositor import componer_capas

            componer_capas(
                video_manim, final, CALIDADES[calidad],
                fondo_3d=fondo_3d, broll=broll_cfg, avatar=avatar_cfg, ass=ass,
                cama=cama, volumen_cama=volumen_cama, outro=outro,
            )
        else:
            quemar_subtitulos(
                video_manim, ass, final, CALIDADES[calidad], estilo_video.resplandor,
                cama=cama, volumen_cama=volumen_cama, outro=outro,
            )
    else:
        avisar("video final", 0.9, "uniendo animación y voz")
        if usa_compositor:
            from .compositor import componer_capas

            componer_capas(
                video_manim, final, CALIDADES[calidad],
                fondo_3d=fondo_3d, broll=broll_cfg, avatar=avatar_cfg,
                cama=cama, volumen_cama=volumen_cama, outro=outro,
            )
        else:
            recodificar(
                video_manim, final, CALIDADES[calidad], estilo_video.resplandor,
                cama=cama, volumen_cama=volumen_cama, outro=outro,
            )

    resultado.duracion = duracion(final)
    avisar("portada", 0.97, NOMBRE_PORTADA)
    resultado.portada = crear_miniatura(carpeta, linea, resultado.duracion)
    if guion.portada is not None:
        try:
            from .portada import crear_portada as _crear_portada_disenada

            _crear_portada_disenada(carpeta, linea, guion)
            if (carpeta / NOMBRE_PORTADA).exists():
                resultado.portada = carpeta / NOMBRE_PORTADA
        except Exception:
            pass
    # Lección 25: la portada queda como cuadro 0 (sirve para las miniaturas al compartir).
    from .postproduccion import emparejar_audio

    emparejar_audio(final)
    from .pilares import mecanica_tiktok

    # Las parejas TikTok arrancan en el primer fotograma; la portada sigue entregándose aparte.
    if (calidad == "final" and resultado.portada is not None and resultado.portada.exists()
            and mecanica_tiktok(guion, tema_usado) is None):
        from .postproduccion import hornear_portada

        antes = resultado.duracion
        hornear_portada(final, resultado.portada, CALIDADES[calidad])
        resultado.duracion = duracion(final)
        if resultado.srt is not None and resultado.duracion > antes + 0.01:
            from .subtitulos import desplazar_srt

            desplazar_srt(resultado.srt, resultado.duracion - antes)
    from .postproduccion import fijar_titulo

    fijar_titulo(final, guion.titulo)
    # Hoja de contactos 3×3 automática para auditar la Prueba del Mudo sin ver todo el video (#7).
    try:
        from .postproduccion import crear_hoja_contactos

        crear_hoja_contactos(final, carpeta / "hoja-contactos.jpg", duracion_s=resultado.duracion)
    except Exception:
        pass
    # Lo que el piso de lectura esperó, medido en la escena (0 en renders antiguos sin la clave).
    resultado.lectura = float(linea.get("silencio_de_lectura") or 0.0)
    resultado.segundos_proceso = time.time() - inicio
    avisar("listo", 1.0, str(final))
    return resultado


def subtitular_video(
    video: Path,
    texto: str | None = None,
    modelo: str = "base",
    carpeta_salida: Path | None = None,
    tema: str | None = None,
) -> Path:
    """Agrega subtítulos estilo CapCut a cualquier video usando Whisper (con la letra del tema)."""
    from . import whisper_sync
    from .postproduccion import quemar_subtitulos, resolucion
    from .subtitulos import Palabra, agrupar, alinear, escribir_ass, escribir_srt

    entorno.preparar()
    if not video.exists():
        raise ErrorMotor(f"No encuentro el video «{video}».")
    tema_usado = cargar_tema(tema, cargar_marca())
    estilo = tema_usado.subtitulos  # antes de escuchar: si el tema no existe, avisa ya
    if not whisper_sync.disponible():
        raise ErrorMotor(
            "Para subtitular videos externos se necesita Whisper.",
            ayuda='Instálalo con: .venv/bin/pip install -e ".[whisper]"',
        )
    if entorno.ffmpeg_con_libass() is None:
        raise ErrorMotor(
            "Tu FFmpeg no puede dibujar subtítulos (le falta libass).",
            ayuda="En Mac: brew install ffmpeg-full",
        )

    nombre = slug(video.stem)
    carpeta = (carpeta_salida or entorno.raiz_proyecto() / "salida" / "subtitulados") / nombre
    carpeta.mkdir(parents=True, exist_ok=True)
    reconocidas = whisper_sync.transcribir(
        video, modelo=modelo, prompt=texto, cache=carpeta / f"whisper-{modelo}.json"
    )
    if texto:  # texto exacto conocido: se muestra tal cual, Whisper solo pone los tiempos
        palabras_guion = texto.split()
        fin = reconocidas[-1][2] if reconocidas else 0.0
        palabras = [
            Palabra(p, a, b)
            for p, (a, b) in zip(palabras_guion, alinear(palabras_guion, reconocidas, fin), strict=True)
        ]
    else:
        palabras = [Palabra(p, a, b) for p, a, b in reconocidas]
    if not palabras:
        raise ErrorMotor("Whisper no encontró voz en el video.")

    ancho, alto = resolucion(video)
    base = min(ancho, alto)
    ass = escribir_ass(
        agrupar(palabras, estilo.max_palabras, estilo.max_caracteres),
        carpeta / "subtitulos.ass",
        estilo,
        ancho=round(1080 * ancho / base),
        alto=round(1080 * alto / base),
    )
    escribir_srt(palabras, carpeta / f"{nombre}.srt")
    salida = carpeta / f"{nombre}_subtitulado.mp4"
    return quemar_subtitulos(video, ass, salida, CALIDADES["final"], tema_usado.resplandor)


def crear_clip_gancho(
    guion: Guion,
    calidad: str = "borrador",
    proveedor: str | None = None,
    voz: str | None = None,
    velocidad: str | None = None,
    salida: Path | None = None,
    progreso: Progreso | None = None,
) -> Path:
    """Renderiza solo cabecera + gancho (sin subtítulos ni recodificación). Devuelve el mp4."""
    import shutil

    marca = cargar_marca()
    clave = resolver_tema(None, guion, marca)
    estilo_base = heredar_acento(cargar_tema(clave, marca), guion, clave)
    estilo = componer_tema(estilo_base, guion)
    verificar_requisitos(subtitulos=False)
    if proveedor == "silencio" or voz == "silencio":
        proveedor, voz = "silencio", "silencio"
    else:
        proveedor = proveedor or marca.voz.proveedor
        voz = voz or guion.voz or marca.voz.nombre
    verificar_voz(proveedor, voz)
    velocidad = velocidad or guion.velocidad or marca.voz.velocidad
    destino = salida or entorno.raiz_proyecto() / "salida" / "ganchos" / slug(guion.titulo) / "gancho.mp4"
    destino.parent.mkdir(parents=True, exist_ok=True)
    if calidad not in CALIDADES:
        raise ErrorMotor(f"Calidad «{calidad}» no existe.", ayuda=f"Opciones: {', '.join(CALIDADES)}")

    def por_bloque(actual: int, total: int, seccion: str) -> None:
        if progreso:
            progreso("animacion", 0.1 + 0.85 * actual / max(total, 1), "gancho")

    crudo, _ = renderizar_manim(
        guion, marca, estilo, calidad, proveedor, voz, velocidad, destino.parent,
        progreso=por_bloque if progreso else None, solo_gancho=True,
        piso=0.0, tono=marca.voz.tono,  # el laboratorio compara ganchos seguidos: el silencio del piso ahí estorba
        didactica=decisiones_para_registro(guion, estilo_base), tema_clave=clave,
    )  # fmt: skip
    shutil.copyfile(crudo, destino)
    if progreso:
        progreso("animacion", 1.0, "clip listo")
    return destino
