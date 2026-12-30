"""Comandos del motor. Se usan desde la carpeta del repo con ``./tpi <comando>``.

./tpi doctor                         ¿está todo instalado?
./tpi ideas "Teorema de Pitágoras"  la IA propone 3 ideas, tú eliges y el motor hace el video completo
./tpi producir "Un bus viaja a…"    guion revisado + video final + kit de publicación, en un comando
./tpi pareja "Un bus viaja a…"      un contenido, dos videos: Instagram explicativo y TikTok de impacto
./tpi redactar foto.jpg --crear      la IA escribe el guion desde un enunciado (y crea el borrador)
./tpi clave                          guarda tu clave de Gemini
./tpi nuevo mi_ejercicio             crea guiones/mi_ejercicio.yaml desde la plantilla
./tpi revisar guiones/x.yaml         revisa el guion (duración, gancho, frases)
./tpi crear guiones/x.yaml           crea el video final
./tpi crear guiones/x.yaml --borrador    versión rápida para revisar
./tpi crear guiones/x.yaml --tema pizarra_cuadriculada  con otra variante de la familia
./tpi subtitular video.mp4           subtítulos estilo CapCut para cualquier video
./tpi temas                          estilos visuales disponibles
./tpi pilares                        los 6 pilares de contenido (color, IG, TikTok, objetivo, KPI)
./tpi emojis                         emojis 3D que puedes poner en el guion
./tpi voces                          voces disponibles en español
./tpi panel                          abre el panel de control en el navegador (solo en este Mac)
./tpi icono                          crea el ícono del panel en el Escritorio y te lo muestra en Finder
./tpi publicar salida/x/x.mp4        portada + título, descripción y hashtags para publicar
./tpi podar                          borra cachés temporales viejos (dibujos 3D, voz, vistas previas y trozos de Manim)
./tpi vista-previa --tema X          3 cuadros de muestra de un estilo
"""

from __future__ import annotations

import argparse
import json
import platform
import re
import subprocess
import sys
import time
import traceback
from pathlib import Path
from typing import Any

from rich.console import Console
from rich.table import Table

from . import __version__
from .entorno import silenciar_avisos
from .errores import ErrorMotor

# soft_wrap: nunca cortar rutas ni comandos con saltos de línea (así se copian y pegan bien)
consola = Console(highlight=False, soft_wrap=True)

AYUDA_VOZ = "edge | gemini | gtts | silencio, o el nombre de una voz (./tpi voces y ./tpi voces --gemini)"

# Con --progreso-json (lo usa el panel), la salida estándar lleva solo líneas JSON
# ({"etapa": …, "avance": 0–1, "detalle": …}) y los mensajes para personas van a la salida de errores.
_JSON = {"activo": False}


def _emitir(**datos: object) -> None:
    sys.stdout.write(json.dumps(datos, ensure_ascii=False, default=str) + "\n")
    sys.stdout.flush()


def _modo_json(args: argparse.Namespace) -> bool:
    if getattr(args, "progreso_json", False) and not _JSON["activo"]:
        _JSON["activo"] = True
        consola.file = sys.stderr
    return _JSON["activo"]


def _progreso_json(etapa: str, avance: float, detalle: str, **extra: object) -> None:
    _emitir(etapa=etapa, avance=avance, detalle=detalle, **extra)


def _ruta_amigable(ruta: Path) -> str:
    try:
        return str(ruta.resolve().relative_to(Path.cwd().resolve()))
    except ValueError:
        return str(ruta)


def _abrir(ruta: Path) -> None:
    comando = ["open", str(ruta)] if platform.system() == "Darwin" else ["xdg-open", str(ruta)]
    try:
        subprocess.Popen(comando, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except OSError:
        pass


def _minutos(segundos: float) -> str:
    m, s = divmod(round(segundos), 60)
    return f"{m} min {s:02d} s" if m else f"{s} s"


def _de_lectura(segundos: float) -> str:
    """Cuántos de esos segundos fueron el piso de lectura, no contenido: se dice siempre igual."""
    return f" · {segundos:.1f} s fueron de lectura" if segundos > 0.05 else ""


def _dividir_voz(valor: str | None) -> tuple[str | None, str | None]:
    """``--voz`` acepta un servicio (edge | gemini | gtts | silencio) o el nombre de una voz.

    Un nombre de voz de Gemini («Charon», «Kore», o una propia «voice_…») va a Gemini; el resto, a edge.
    """
    from .voz_gemini import es_voz_de_gemini

    proveedores = ("edge", "gemini", "gtts", "silencio")  # los de voces.PROVEEDORES, sin importar Manim
    if not valor:
        return None, None
    if valor in proveedores:
        return valor, None
    return ("gemini", valor) if es_voz_de_gemini(valor) else ("edge", valor)


# ------------------------------------------------------------------------------------------
# Comandos
# ------------------------------------------------------------------------------------------


def cmd_doctor(args: argparse.Namespace) -> int:
    from dataclasses import asdict

    from .doctor import diagnosticar

    json_activo = _modo_json(args)
    consola.print("[bold]🩺 Diagnóstico del motor de video[/]\n")
    with consola.status("Revisando… (la primera vez puede tardar unos segundos)"):
        chequeos = diagnosticar(probar_red=args.red)
    if json_activo:
        _emitir(etapa="resultado", avance=1.0, chequeos=[asdict(c) for c in chequeos])
    iconos = {"ok": "[green]✅[/]", "falla": "[red]❌[/]", "opcional": "[yellow]➖[/]"}
    for c in chequeos:
        consola.print(f"{iconos[c.estado]} [bold]{c.nombre}[/]: {c.detalle}")
        if c.ayuda and c.estado != "ok":
            consola.print(f"     [yellow]→ {c.ayuda}[/]")
    fallas = [c for c in chequeos if c.estado == "falla"]
    if fallas:
        consola.print(f"\n[red]Hay {len(fallas)} cosa(s) por arreglar.[/] Sigue las flechas amarillas.")
        return 1
    consola.print(
        "\n[green bold]Todo listo para crear videos.[/] Prueba: ./tpi crear guiones/ejemplos/fisica_caida_libre.yaml --borrador"
    )
    return 0


def cmd_nuevo(args: argparse.Namespace) -> int:
    from .entorno import PLANTILLAS_DIR, raiz_proyecto
    from .render import slug

    nombre = slug(args.nombre).replace("-", "_")
    destino = raiz_proyecto() / "guiones" / f"{nombre}.yaml"
    if destino.exists() and not args.forzar:
        raise ErrorMotor(
            f"Ya existe {_ruta_amigable(destino)}.",
            ayuda="Usa otro nombre o agrega --forzar para reemplazarlo.",
        )
    plantilla = (PLANTILLAS_DIR / "guion_base.yaml").read_text(encoding="utf-8")
    destino.parent.mkdir(parents=True, exist_ok=True)
    # La línea «materia:» de la plantilla, sea cual sea su valor (un replace fijo fallaba en silencio)
    texto = re.sub(r"^(materia:\s*)\S+", rf"\g<1>{args.materia}", plantilla, count=1, flags=re.MULTILINE)
    destino.write_text(texto, encoding="utf-8")
    consola.print(f"[green]✅ Creado {_ruta_amigable(destino)}[/]")
    consola.print("Siguiente: edítalo con tu ejercicio y luego:")
    consola.print(f"  ./tpi revisar {_ruta_amigable(destino)}")
    consola.print(f"  ./tpi crear {_ruta_amigable(destino)} --borrador")
    return 0


def _mostrar_revision(ruta: str) -> bool:
    from .config import cargar_marca
    from .guion import cargar_guion
    from .revision import revisar

    guion = cargar_guion(ruta)
    rev = revisar(guion, cargar_marca().cierre.voz)
    n = len(guion.pasos)
    consola.print(
        f"[bold]📋 {guion.titulo}[/]  ({guion.etiqueta_materia.lower()}, {n} paso{'' if n == 1 else 's'})"
    )
    color = "green" if 30 <= rev.segundos <= 100 else "yellow"
    consola.print(
        f"[{color}]⏱  Duración estimada: ~{rev.segundos:.0f} s[/] ({rev.palabras} palabras, {rev.bloques} bloques de voz)"
    )
    if not rev.avisos:
        consola.print("[green]✅ Sin observaciones. ¡Buen guion![/]")
        return True
    tabla = Table(show_header=True, header_style="bold", box=None, padding=(0, 1))
    tabla.add_column("")
    tabla.add_column("Dónde")
    tabla.add_column("Observación")
    for aviso in rev.avisos:
        icono = "⚠️ " if aviso.nivel == "advertencia" else "💡"
        tabla.add_row(icono, aviso.donde, aviso.mensaje)
    consola.print(tabla)
    return True


def cmd_revisar(args: argparse.Namespace) -> int:
    _mostrar_revision(args.guion)
    return 0


def cmd_crear(args: argparse.Namespace) -> int:
    from .render import crear_video

    json_activo = _modo_json(args)

    proveedor, voz = _dividir_voz(args.voz)

    if getattr(args, "asesorar", False):
        from . import ia
        from .asesor_visual import aplicar_decisiones, asesorar_guion

        usar_ia = bool(ia.obtener_clave())
        res_as = asesorar_guion(
            Path(args.guion),
            usar_ia=usar_ia,
            avisar=lambda msg, _m: consola.print(f"[yellow]↻ {msg}[/]"),
        )
        if res_as.decisiones:
            n_as = aplicar_decisiones(Path(args.guion), res_as.decisiones)
            consola.print(
                f"[green]🎨 Asesor Visual ({res_as.puntaje_visual}/100): {n_as} ajuste(s) aplicados antes de renderizar.[/]"
            )
        else:
            consola.print(f"[green]🎨 Asesor Visual ({res_as.puntaje_visual}/100): sin ajustes necesarios.[/]")

    if getattr(args, "ambas_redes", False):
        from .render import crear_video_ambas_redes

        calidad = "borrador" if args.borrador else "final"
        consola.print(f"\n[bold]🎬 Renderizando en paralelo Instagram + TikTok ({calidad}) desde un solo YAML…[/]\n")
        salidas = crear_video_ambas_redes(
            args.guion,
            calidad=calidad,
            proveedor=proveedor,
            voz=voz,
            velocidad=args.velocidad,
            subtitulos=not args.sin_subtitulos,
            sincronizar=args.sincronizar,
            modelo_whisper=args.modelo,
            carpeta_salida=Path(args.salida) if args.salida else None,
            piso=getattr(args, "piso_lectura", None),
            musica=getattr(args, "musica", None),
        )
        for red_nom, mp4 in salidas.items():
            consola.print(f"[green bold]✅ {red_nom.upper()}:[/] {_ruta_amigable(mp4)}")
        return 0

    if not getattr(args, "revisado", False):  # redactar ya mostró la revisión
        _mostrar_revision(args.guion)
    calidad = "borrador" if args.borrador else "final"
    consola.print(
        f"\n[bold]🎬 Creando video ({calidad})…[/] la voz se genera con internet; "
        "las animaciones pueden tardar unos minutos.\n"
    )
    resultado = crear_video(
        args.guion,
        calidad=calidad,
        proveedor=proveedor,
        voz=voz,
        velocidad=args.velocidad,
        subtitulos=not args.sin_subtitulos,
        sincronizar=args.sincronizar,
        modelo_whisper=args.modelo,
        carpeta_salida=Path(args.salida) if args.salida else None,
        tema=getattr(args, "tema", None),
        piso=getattr(args, "piso_lectura", None),
        musica=getattr(args, "musica", None),
        progreso=_progreso_json if json_activo else None,
    )
    publicacion, kit_aviso = (
        _kit_tras_crear(resultado.video, json_activo, con_carrusel=getattr(args, "carrusel", False))
        if getattr(args, "kit", False) or getattr(args, "carrusel", False)
        else (None, None)
    )
    if json_activo:
        _emitir(etapa="resultado", avance=1.0, video=resultado.video, srt=resultado.srt, tema=resultado.tema,
                portada=resultado.portada, duracion=round(resultado.duracion, 1), lectura=round(resultado.lectura, 1),
                segundos=round(resultado.segundos_proceso), publicacion=publicacion,
                kit_aviso=kit_aviso)  # fmt: skip
    nombres = {"voz": "marcas exactas de la voz", "whisper": "Whisper", "estimado": "tiempos estimados"}
    fuentes = ", ".join(nombres[f] for f in sorted(resultado.fuentes_tiempo)) or "sin subtítulos"
    ruta = _ruta_amigable(resultado.video)
    consola.print(f"\n[green bold]✅ Video listo:[/] {ruta}")
    consola.print(
        f"   Estilo: {resultado.tema} · Duración: {resultado.duracion:.1f} s{_de_lectura(resultado.lectura)} · "
        f"Proceso: {_minutos(resultado.segundos_proceso)} · Subtítulos: {fuentes}"
    )
    if resultado.srt:
        consola.print(f"   Subtítulos para YouTube: {_ruta_amigable(resultado.srt)}")
    if resultado.portada:
        consola.print(f"   Portada: {_ruta_amigable(resultado.portada)}")
    try:
        from .auditoria import auditar_video

        aud = auditar_video(resultado.video, muestras=6)
        es_borrador = bool(getattr(args, "borrador", False))
        hallazgos = [
            h
            for h in aud.hallazgos
            if not (es_borrador and h.leccion == "Lección 3")
        ]
        if hallazgos:
            consola.print(
                f"   [yellow]🔍 Auditoría post-render ({aud.cuadros_revisados} cuadros): "
                f"{len(hallazgos)} observación(es)[/]"
            )
            for h in hallazgos[:5]:
                consola.print(f"      • [{h.leccion}] {h.mensaje}")
        else:
            consola.print(
                f"   [green]🔍 Auditoría post-render ({aud.cuadros_revisados} cuadros): "
                "0 hallazgos (Lecciones OK)[/]"
            )
    except Exception:
        pass
    consola.print(f'   Para verlo: [bold]open "{ruta}"[/]')
    if args.abrir:
        _abrir(resultado.video)
    return 0


def _kit_tras_crear(
    video: Path, json_activo: bool, con_carrusel: bool = False
) -> tuple[Path | None, str | None]:
    """El kit de publicación justo después del video: ``(publicacion.md, aviso)``.

    Si falla, el video ya hecho no se pierde y el aviso dice por qué (el panel lo muestra: antes solo
    se escribía en la terminal y la pantalla decía «Listo» sin textos para publicar).
    """
    from .publicar import crear_kit

    if json_activo:
        _emitir(etapa="publicando", avance=0.99, detalle="Armando los textos para publicar…")
    try:
        kit = crear_kit(Path(video), con_carrusel=con_carrusel)
    except Exception as e:  # el video está listo: el kit se puede repetir con ./tpi publicar
        mensaje = e.mensaje if isinstance(e, ErrorMotor) else str(e)
        aviso = f"El video quedó listo, pero los textos para publicar no: {mensaje}"
        consola.print(f"[yellow]⚠  {aviso}[/]")
        return None, aviso
    if kit.aviso:
        consola.print(f"   [yellow]{kit.aviso}[/]")
    consola.print(f"   Textos para publicar: {_ruta_amigable(kit.archivo)}")
    return kit.archivo, kit.aviso


def cmd_redibujar(args: argparse.Namespace) -> int:
    from .ia import MODELO_POR_DEFECTO
    from .redactor import redibujar_paso

    json_activo = _modo_json(args)

    def avisar(mensaje: str) -> None:
        if json_activo:
            _emitir(etapa="redactando", avance=0.0, detalle=mensaje)
        consola.print(f"[dim]→ {mensaje}[/dim]")

    ruta = redibujar_paso(
        args.guion, args.paso, args.tipo, modelo=args.modelo or MODELO_POR_DEFECTO, avisar=avisar
    )
    if json_activo:
        _emitir(etapa="resultado", avance=1.0, guion=ruta, paso=args.paso, tipo=args.tipo)
    consola.print(f"[green bold]✅ Paso {args.paso} con dibujo nuevo:[/] {_ruta_amigable(ruta)}")
    return 0


def cmd_subtitular(args: argparse.Namespace) -> int:
    from .render import subtitular_video

    texto = Path(args.texto).read_text(encoding="utf-8") if args.texto else None
    with consola.status("Escuchando el audio con Whisper y quemando subtítulos…"):
        salida = subtitular_video(
            Path(args.video),
            texto=texto,
            modelo=args.modelo,
            carpeta_salida=Path(args.salida) if args.salida else None,
            tema=args.tema,
        )
    ruta = _ruta_amigable(salida)
    consola.print(f'[green bold]✅ Listo:[/] {ruta}\n   Para verlo: [bold]open "{ruta}"[/]')
    if args.abrir:
        _abrir(salida)
    return 0


def cmd_clave(args: argparse.Namespace) -> int:
    from getpass import getpass

    from .ia import URL_CLAVE, guardar_clave, probar_clave

    consola.print(f"🔑 Crea tu clave gratis en [bold]{URL_CLAVE}[/] (botón «Create API key») y cópiala.")
    clave = getpass("Pega aquí tu clave (no se verá mientras la pegas) y presiona Enter: ").strip()
    if not args.sin_probar:
        with consola.status("Probando la clave con Gemini…"):
            probar_clave(clave)
    ruta = guardar_clave(clave)
    consola.print(
        f"[green]✅ Clave guardada en {ruta.name}[/] (queda solo en este computador; nunca se sube a GitHub)."
    )
    consola.print('Prueba: ./tpi redactar "Una escalera de 5 m se apoya en una pared…" --crear --abrir')
    return 0


def cmd_cuota(args: argparse.Namespace) -> int:
    from .ia import MODELOS_GRATUITOS, URL_CUOTA, cliente, estado_de_cuota

    consola.print(
        "📊 Reviso qué cupo gratuito queda en cada modelo (una pregunta mínima por modelo, "
        f"{len(MODELOS_GRATUITOS)} en total)."
    )
    conexion = cliente(con_reintentos=False)  # reintentar aquí sería esperar medio minuto por modelo
    with consola.status("Consultando Gemini…"):
        estados = estado_de_cuota(conexion, list(MODELOS_GRATUITOS))
    etiquetas = {"ok": "✅ con cupo", "sin cupo": "❌ sin cupo hoy", "saturado": "🕐 saturado ahora",
                 "bloqueado": "⚠️  sin permiso"}  # fmt: skip
    for modelo, estado in estados:
        consola.print(f"   [bold]{etiquetas.get(estado, estado):17}[/] {modelo}")
    vivos = [m for m, e in estados if e == "ok"]
    consola.print()
    if vivos:
        consola.print(f'   Puedes redactar ahora con: [bold]./tpi redactar "…" --modelo {vivos[0]}[/]')
        consola.print("   (y si ese se agota a mitad de camino, el motor pasa solo al siguiente).")
    else:
        consola.print("   Ninguno tiene cupo ahora: se reinicia de madrugada (medianoche hora del Pacífico).")
        consola.print("   Mientras tanto puedes escribir el guion a mano y crear el video igual.")
    consola.print(f"   Tu uso, modelo por modelo: {URL_CUOTA}")
    return 0


def cmd_completar_niveles(args: argparse.Namespace) -> int:
    """Escribe con la IA los guiones que faltan para que cada nivel tenga las tres materias."""
    from .completar import completar, huecos

    json_activo = _modo_json(args)
    lista = huecos(args.publico, args.nivel, args.materia)
    if not lista:
        consola.print("[green bold]✅ Todos los niveles pedidos ya tienen las tres materias.[/]")
        if json_activo:
            _emitir(etapa="resultado", avance=1.0, escritos=[], faltan=0)
        return 0
    elegidos = lista[: max(1, args.maximo)]
    consola.print(
        f"[bold]Faltan {len(lista)} guion(es).[/] " + ("Escribiría:" if args.simular else "Escribo:")
    )
    for h in elegidos:
        consola.print(f"   • {h.texto}")
    if args.simular:
        return 0

    def avisar(mensaje: str) -> None:
        if json_activo:
            _emitir(etapa="redactando", avance=0.0, detalle=mensaje)
        consola.print(f"   [dim]{mensaje}[/]")

    escritos, fallidos = completar(elegidos, avisar=avisar)
    for h, ruta in escritos:
        consola.print(f"[green]✅ {h.nivel} · {h.materia}:[/] {_ruta_amigable(ruta)}")
    for h, motivo in fallidos:
        consola.print(f"[yellow]⚠  {h.texto}: {motivo}[/]")
    faltan = len(lista) - len(escritos)
    consola.print(f"\nEscribí {len(escritos)}; faltan {faltan}. Revísalos en Aprobación de Guiones (QC).")
    if json_activo:
        _emitir(etapa="resultado", avance=1.0, escritos=[str(r) for _h, r in escritos], faltan=faltan)
    return 0 if escritos or not fallidos else 1


def cmd_redactar(args: argparse.Namespace) -> int:
    from .ia import MODELO_POR_DEFECTO
    from .redactor import redactar

    json_activo = _modo_json(args)

    def avisar(mensaje: str, estado=None) -> None:
        if json_activo:
            _emitir(etapa="redactando", avance=0.0, detalle=mensaje)
        if estado is not None:
            estado.update(mensaje)

    _contenido_de(getattr(args, "contenido_json", None))  # un JSON malo avisa antes de llamar a la IA
    with consola.status("Preparando…") as estado:
        resultado = redactar(
            " ".join(args.enunciado),  # sin comillas, la terminal lo separa en palabras
            materia=args.materia,
            nivel=args.nivel,
            carrera=getattr(args, "carrera", None),
            modelo=args.modelo or MODELO_POR_DEFECTO,
            nombre=args.nombre,
            forzar=args.forzar,
            revisar_con_ia=not args.sin_revision,
            molde=getattr(args, "molde", None),
            avisar=lambda mensaje: avisar(mensaje, estado),
            contenido=_contenido_de(getattr(args, "contenido_json", None)),
        )
    if json_activo:
        _emitir(etapa="guion", avance=1.0, guion=resultado.ruta, supuestos=resultado.supuestos,
                pendientes=resultado.pendientes, revisado_por_ia=resultado.revisado_por_ia)  # fmt: skip
    ruta = _ruta_amigable(resultado.ruta)
    consola.print(f"[green bold]✅ Guion listo:[/] {ruta}")
    if resultado.revisado_por_ia and not resultado.pendientes:
        consola.print("   Fórmulas compiladas y cálculos revisados por la IA: sin observaciones.")
    for supuesto in resultado.supuestos:
        consola.print(f"   [cyan]ℹ Supuesto de la IA:[/] {supuesto}")
    if resultado.pendientes:
        consola.print("[yellow]⚠️  Quedaron observaciones (también están al inicio del archivo):[/]")
        for p in resultado.pendientes:
            consola.print(f"   [yellow]• {p}[/]")
    consola.print()
    _mostrar_revision(str(resultado.ruta))
    consola.print("\n[bold]⚠️  Revisa la matemática antes de publicar:[/] la IA puede equivocarse.")
    if args.crear:
        consola.print()
        cmd_crear(
            argparse.Namespace(
                guion=str(resultado.ruta), borrador=True, voz=None, velocidad=None, sin_subtitulos=False,
                sincronizar="auto", modelo="base", salida=None, abrir=args.abrir, revisado=True, tema=None,
                progreso_json=json_activo,
            )
        )  # fmt: skip
    else:
        consola.print(f"   Para corregirlo: open -e {ruta}")
        consola.print(f"   Para verlo:      ./tpi crear {ruta} --borrador --abrir")
    return 0


_RES_DEL_ARG = {"ig": "instagram", "instagram": "instagram", "tt": "tiktok", "tiktok": "tiktok"}


def _valor_de_arg(texto: str) -> Any:
    """``8`` vuelve 8, ``true`` vuelve True, ``21:00`` sigue siendo texto."""
    if texto.lower() in ("true", "false"):
        return texto.lower() == "true"
    try:
        return int(texto)
    except ValueError:
        return texto


def _parametros_de_args(valores: list[str]) -> dict[str, Any]:
    """Los ``--parametro`` de la línea a lo que entiende ``producir_pareja``.

    Forma: ``RED.CLAVE=VALOR`` (``tiktok.cuenta_atras=8``). Sin la red delante, la perilla va a las
    dos mitades. Qué clave existe lo comprueba el motor al aplicarlas: así la lista de perillas no se
    duplica aquí ni se queda desactualizada.
    """
    parametros: dict[str, Any] = {}
    for forma in valores or []:
        texto = (forma or "").strip()
        clave, igual, valor = texto.partition("=")
        if not igual or not clave.strip() or not valor.strip():
            raise ErrorMotor(
                f"No entiendo el parámetro «{forma}»: se escribe RED.CLAVE=VALOR.",
                ayuda="Ejemplos: --parametro tiktok.cuenta_atras=8 · --parametro instagram.publicar_a_las=21:00",
            )  # fmt: skip
        nombre = clave.strip()
        red, punto, suelto = nombre.rpartition(".")
        if punto:
            if red.lower() not in _RES_DEL_ARG:
                raise ErrorMotor(
                    f"No conozco la red «{red}» del parámetro «{forma}».",
                    ayuda="Usa tiktok. o instagram. (también valen tt. e ig.), o escribe solo la clave.",
                )
            parametros.setdefault(_RES_DEL_ARG[red.lower()], {})[suelto.strip()] = _valor_de_arg(valor.strip())
        else:
            parametros[nombre] = _valor_de_arg(valor.strip())
    return parametros


def cmd_pareja(args: argparse.Namespace) -> int:
    """Un contenido, dos videos: Instagram explicativo y TikTok de impacto."""
    from .historial_moldes import registrar_pareja
    from .ia import MODELO_POR_DEFECTO
    from .pareja import clasificar_contenido, plan_de_pareja, producir_pareja

    json_activo = _modo_json(args)
    contenido = " ".join(args.contenido)
    # Lo pedido a mano le gana al pilar; el motor deja la traza de qué aplicó y qué se sobrescribió.
    pedidos = _parametros_de_args(getattr(args, "parametro", None) or [])

    def avisar(mensaje: str, estado=None) -> None:
        if json_activo:
            _emitir(etapa="pareja", avance=0.0, detalle=mensaje)
        if estado is not None:
            estado.update(mensaje)

    if args.solo_forma:
        with consola.status("Revisando el molde con el cazador y el experto…") as estado:
            forma = clasificar_contenido(
                contenido,
                materia=args.materia,
                nivel=args.nivel,
                modelo=args.modelo or MODELO_POR_DEFECTO,
                molde_forzado=args.molde,
                avisar=lambda mensaje: avisar(mensaje, estado),
            )
        plan = plan_de_pareja(forma.molde)
        if json_activo:
            _emitir(
                etapa="pareja-forma",
                avance=1.0,
                molde=forma.molde,
                confianza=forma.confianza,
                candidatos=forma.candidatos,
            )
        consola.print(f"[green bold]Molde elegido:[/] {forma.molde} · color {plan.familia}")
        consola.print(f"   Título: {forma.titulo}")
        consola.print(f"   Idea central: {forma.idea_central}")
        consola.print(f"   Confianza: {forma.confianza}/100")
        if forma.alternativa:
            consola.print(f"   Alternativa: {forma.alternativa} — {forma.por_que_alternativa}")
        if forma.por_que:
            consola.print(f"   Por qué: {forma.por_que}")
        if forma.gancho_ig:
            consola.print(f"   Gancho Instagram: {forma.gancho_ig}")
        if forma.gancho_tt:
            consola.print(f"   Gancho TikTok: {forma.gancho_tt}")
        if forma.riesgo:
            consola.print(f"   Riesgo: {forma.riesgo}")
        if forma.alerta:
            consola.print(f"[yellow]   ⚠ {forma.alerta}[/]")
        return 0

    with consola.status("Eligiendo la forma y escribiendo los dos guiones…") as estado:
        resultado = producir_pareja(
            contenido,
            materia=args.materia,
            nivel=args.nivel,
            modelo=args.modelo or MODELO_POR_DEFECTO,
            nombre=args.nombre,
            render=False,
            forzar=args.forzar,
            molde_forzado=args.molde,
            registrar=registrar_pareja,
            parametros=pedidos,
            avisar=lambda mensaje: avisar(mensaje, estado),
        )

    forma, plan = resultado.forma, resultado.plan
    if json_activo:
        _emitir(
            etapa="pareja-guiones",
            avance=0.0,
            molde=forma.molde,
            familia=plan.familia,
            confianza=forma.confianza,
            guiones=[str(g.ruta) for g in resultado.guiones],
            avisos=resultado.avisos,
            parametros=resultado.parametros,
        )
    consola.print(f"[green bold]✅ Pareja lista:[/] {forma.molde} · color {plan.familia}")
    consola.print(f"   Idea central: {forma.idea_central}")
    if forma.confianza:
        consola.print(f"   Confianza del experto: {forma.confianza}/100")
    if forma.alerta:
        consola.print(f"[yellow]   ⚠ {forma.alerta}[/]")
    for guion, mitad in zip(resultado.guiones, (plan.ig, plan.tiktok)):
        consola.print(f"   {mitad.red.capitalize()}: [bold]{mitad.tema}[/] → {_ruta_amigable(guion.ruta)}")
    if resultado.avisos:
        consola.print("   [bold]Conducta del pilar:[/]")
        for aviso in resultado.avisos:
            consola.print(f"   {aviso}")
    if resultado.parametros:
        consola.print("   [bold]Parámetros del pilar aplicados:[/]")
        for linea in resultado.parametros:
            consola.print(f"   {linea}")

    if not args.sin_render:
        from .render import crear_video

        videos = []
        for guion, mitad in zip(resultado.guiones, (plan.ig, plan.tiktok)):
            with consola.status(f"Creando el video de {mitad.red}…") as estado:
                avisar(f"Renderizando {mitad.red}.", estado)
                videos.append(crear_video(guion.ruta, calidad="final"))
        resultado.videos = videos

    if json_activo:
        _emitir(
            etapa="pareja-lista",
            avance=1.0,
            molde=forma.molde,
            familia=plan.familia,
            guiones=[str(g.ruta) for g in resultado.guiones],
            videos=[str(v.video) for v in resultado.videos],
            avisos=resultado.avisos,
            parametros=resultado.parametros,
        )
    for video in resultado.videos:
        consola.print(f"   🎬 Video: {_ruta_amigable(video.video)}")
        if args.abrir:
            _abrir(video.video)
    if args.sin_render:
        consola.print("\n   Para crear los videos: ./tpi crear <guion> --tema <tema> (uno por guion)")
    return 0


# ------------------------------------------------------------------------------------------
# Ideas de video y producción completa (de la idea al video listo para publicar)
# ------------------------------------------------------------------------------------------


def _producir(
    args: argparse.Namespace,
    valor: str,
    materia: str | None = None,
    nivel: str | None = None,
    gancho: str | None = None,
    titulo: str | None = None,
    segundos: int | None = None,
    dificultad: str | None = None,
    molde: str | None = None,
    gancho_variante: dict | None = None,
    gancho_variantes: list[dict] | None = None,
    contenido: Any = None,
) -> int:
    """Guion revisado + video + kit de publicación en un solo paso, y lo muestra.

    ``contenido``: el de la idea elegida. Lo que la persona pide con ``--contenido-json`` le gana.
    """
    from .ia import MODELO_POR_DEFECTO
    from .ideas import producir
    from .redactor import promesa_incumplida

    json_activo = _modo_json(args)
    proveedor, voz = _dividir_voz(getattr(args, "voz", None))
    molde = molde if molde is not None else getattr(args, "molde", None)
    variante = (
        gancho_variante if gancho_variante is not None else _json_de(getattr(args, "gancho_json", None))
    )
    variantes = (
        gancho_variantes if gancho_variantes is not None else _json_de(getattr(args, "ganchos_json", None))
    )
    pedido = _contenido_de(getattr(args, "contenido_json", None))
    contenido = pedido if pedido is not None else contenido

    def avisar(mensaje: str) -> None:
        if json_activo:
            _emitir(etapa="redactando", avance=0.0, detalle=mensaje)
        else:
            consola.print(f"[dim]→ {mensaje}[/dim]")

    def progreso(etapa: str, avance: float, detalle: str) -> None:
        _progreso_json(etapa, avance, detalle)

    prometido = segundos if segundos is not None else getattr(args, "segundos", None)
    resultado = producir(
        valor,
        materia=materia if materia is not None else getattr(args, "materia", None),
        nivel=nivel if nivel is not None else getattr(args, "nivel", None),
        modelo=getattr(args, "modelo", None) or MODELO_POR_DEFECTO,
        nombre=getattr(args, "nombre", None),
        forzar=getattr(args, "forzar", False),
        calidad="borrador" if getattr(args, "borrador", False) else "final",
        tema=getattr(args, "estilo", None),
        proveedor=proveedor,
        voz=voz,
        velocidad=getattr(args, "velocidad", None),
        subtitulos=not getattr(args, "sin_subtitulos", False),
        sincronizar=getattr(args, "sincronizar", "auto"),
        revisar_con_ia=not getattr(args, "sin_revision", False),
        con_kit=not getattr(args, "sin_kit", False),
        gancho=gancho if gancho is not None else getattr(args, "gancho", None),
        titulo=titulo if titulo is not None else getattr(args, "titulo", None),
        segundos=prometido,
        piso=getattr(args, "piso_lectura", None),
        dificultad=dificultad if dificultad is not None else getattr(args, "dificultad", None),
        molde=molde,
        gancho_variante=variante,
        gancho_variantes=variantes,
        avisar=avisar,
        progreso=progreso if json_activo else None,
        contenido=contenido,
    )

    if json_activo:
        _emitir(
            etapa="resultado", avance=1.0,
            guion=resultado.ruta_guion, video=resultado.video, srt=resultado.srt,
            tema=resultado.tema, duracion=round(resultado.duracion, 1), prometido=prometido,
            lectura=round(resultado.lectura, 1),
            portada=resultado.portada, publicacion=resultado.publicacion,
            supuestos=resultado.redaccion.supuestos, pendientes=resultado.redaccion.pendientes,
            revisado_por_ia=resultado.redaccion.revisado_por_ia,
            molde=resultado.guion.molde, gancho=resultado.guion.gancho.texto,
        )  # fmt: skip
    rutas = {"guion": resultado.ruta_guion, "video": resultado.video, "portada": resultado.portada,
             "kit": resultado.publicacion}  # fmt: skip
    nombres = {"voz": "marcas exactas de la voz", "whisper": "Whisper", "estimado": "tiempos estimados"}
    fuentes = ", ".join(nombres[f] for f in sorted(resultado.fuentes_tiempo)) or "sin subtítulos"
    consola.print()
    for etiqueta, ruta in rutas.items():
        if ruta is not None:
            consola.print(f"[green]✅[/] [bold]{etiqueta.capitalize()}:[/] {_ruta_amigable(Path(ruta))}")
    consola.print(
        f"   Estilo: {resultado.tema} · Duración: {resultado.duracion:.1f} s{_de_lectura(resultado.lectura)}"
        f" · Subtítulos: {fuentes}"
    )
    if prometido:
        # Los segundos que el piso de lectura esperó no son contenido de más: no se los cobramos a la promesa.
        lectura = _de_lectura(resultado.lectura)
        if promesa_incumplida(resultado.duracion, prometido, resultado.lectura):
            consola.print(
                f"   [yellow]⚠️ La idea prometió ≈{prometido} s y el video duró "
                f"{resultado.duracion:.1f} s{lectura}: acorta pasos en el guion.[/]"
            )
        else:
            consola.print(f"   [dim]Prometido en la idea: ≈{prometido} s · cumplido{lectura}.[/]")
    for supuesto in resultado.redaccion.supuestos:
        consola.print(f"   [cyan]ℹ Supuesto de la IA:[/] {supuesto}")
    for pendiente in resultado.redaccion.pendientes:
        consola.print(f"   [yellow]⚠️  Por revisar:[/] {pendiente}")
    if resultado.kit_aviso:
        consola.print(f"   [yellow]{resultado.kit_aviso}[/]")
    consola.print(f'   Para verlo: [bold]open "{_ruta_amigable(resultado.video)}"[/]')
    if resultado.publicacion:
        consola.print(f'   Para copiar los textos: open -e "{_ruta_amigable(resultado.publicacion)}"')
    if getattr(args, "abrir", False):
        _abrir(resultado.video)
    return 0


def cmd_producir(args: argparse.Namespace) -> int:
    _modo_json(args)
    consola.print(
        "[bold]🎬 Video completo[/] (guion revisado por IA → video final → kit de publicación).\n"
        "   Dura varios minutos: la animación se crea ahora, no hay que repetirla después.\n"
    )
    # sin comillas: la terminal separa el enunciado en palabras
    return _producir(args, " ".join(args.enunciado))


def _mostrar_ideas(ideas: list, tema: str | None, mostrar_ganchos: bool = False) -> None:
    from .ideas import ANGULOS, DIFICULTADES

    consola.print(f"\n[bold]🎬 3 ideas[/]{' para «' + tema + '»' if tema else ''}:\n")
    for n, idea in enumerate(ideas, 1):
        consola.print(f" [bold cyan]{n}[/]  [bold]{idea.emoji} {ANGULOS[idea.angulo]}[/] · {idea.titulo}")
        consola.print(f"    [bold]Gancho:[/] {idea.gancho}")
        if mostrar_ganchos:
            for g in idea.ganchos:
                consola.print(f"      [dim]· {g.estilo}: «{g.texto}»[/]")
        consola.print(f"    [bold]El ejercicio:[/] {idea.enunciado}")
        nivel_dif = DIFICULTADES.get(idea.dificultad, "")
        consola.print(
            f"    [bold]Nivel:[/] {idea.nivel} · {idea.materia.upper()}"
            + (f" · [cyan]{nivel_dif}[/]" if nivel_dif else "")
            + f" · [yellow]≈{idea.segundos} s[/]"
        )
        consola.print(f"    [dim]{idea.porque}[/]\n")


def cmd_ideas(args: argparse.Namespace) -> int:
    from .ia import MODELO_POR_DEFECTO
    from .ideas import proponer_ideas

    json_activo = _modo_json(args)
    _contenido_de(getattr(args, "contenido_json", None))  # un JSON malo avisa antes de llamar a la IA
    tema = " ".join(args.tema).strip() or None
    modelo = args.modelo or MODELO_POR_DEFECTO
    evitadas: list[str] = list(args.evitar or [])
    eleccion = args.elegir

    while True:
        ideas = proponer_ideas(
            tema=tema,
            materia=args.materia,
            nivel=args.nivel,
            dificultad=args.dificultad,
            modelo=modelo,
            evitar=evitadas,
            avisar=lambda m: _emitir(etapa="redactando", avance=0.0, detalle=m)
            if json_activo
            else consola.print(f"[dim]→ {m}[/dim]"),
        )  # fmt: skip
        if json_activo:
            # El panel muestra las tarjetas y sigue con `tpi producir`: sin preguntar, termina aquí.
            _emitir(
                etapa="resultado", avance=1.0, tema=tema or "",
                ideas=[i.model_dump() for i in ideas],
            )  # fmt: skip
            if eleccion is None:
                return 0
        else:
            _mostrar_ideas(ideas, tema, mostrar_ganchos=args.ganchos)
            if args.sin_video:
                return 0
        if eleccion is None:
            try:
                respuesta = input("\nElige 1, 2 o 3 · [Enter] otras 3 ideas · [q] salir: ").strip().lower()
            except (EOFError, KeyboardInterrupt):
                consola.print("\n[yellow]Cancelado.[/]")
                return 130
            if respuesta in ("q", "salir", "s"):
                consola.print("Cancelado: ninguna idea te convenció.")
                return 130
            if respuesta == "":
                evitadas += [i.titulo for i in ideas]
                continue
            if not respuesta.isdigit() or not 1 <= int(respuesta) <= len(ideas):
                consola.print("[yellow]Escribe 1, 2 o 3 (Enter para ver otras 3, q para salir).[/]")
                continue
            eleccion = int(respuesta)
        if not 1 <= eleccion <= len(ideas):
            raise ErrorMotor(
                f"La idea {eleccion} no está en la lista (hay {len(ideas)}).",
                ayuda='Ej. ./tpi ideas "Porcentajes" --elegir 2',
            )
        elegida = ideas[eleccion - 1]
        consola.print(f"\n[bold]🎬 Voy con «{elegida.titulo}»[/] ({elegida.emoji})\n")
        return _producir(
            args,
            elegida.enunciado,
            materia=args.materia,
            nivel=elegida.nivel,
            gancho=elegida.gancho,
            titulo=elegida.titulo,
            segundos=elegida.segundos,
            dificultad=args.dificultad or elegida.dificultad or None,
            molde=elegida.molde or None,
            gancho_variante=elegida.ganchos[0].model_dump() if elegida.ganchos else None,
            gancho_variantes=[g.model_dump() for g in elegida.ganchos] or None,
            contenido=elegida.contenido,
        )


def _contenido_de(valor: str | None) -> Any:
    """``--contenido-json``: el JSON (o un archivo con él) validado en el borde; vacío = automático."""
    from pydantic import ValidationError

    from .guion import Contenido, explicar_errores

    if not valor or not str(valor).strip():
        return None
    texto = str(valor)
    if not texto.lstrip().startswith("{"):
        ruta = Path(texto).expanduser()
        if not ruta.is_file():
            raise ErrorMotor(
                "No entendí el contenido pedido.",
                ayuda='Usa un JSON, ej. {"intenciones": ["mito"], "objetivo": "Qué se aprende"}, o la ruta a un archivo con él.',
            )
        texto = ruta.read_text(encoding="utf-8")
    datos = _json_de(texto)
    try:
        return Contenido.model_validate(datos)
    except ValidationError as e:
        detalle = "; ".join(explicar_errores(e))
        raise ErrorMotor(
            f"El contenido pedido no sirve: {detalle}",
            ayuda="intenciones: dato, mito, error o ejercicio (sin repetir); objetivo: una frase.",
        ) from e


def _json_de(valor: str | None) -> Any:
    if not valor:
        return None
    try:
        return json.loads(valor)
    except json.JSONDecodeError as e:
        raise ErrorMotor("No entendí el JSON que llegó del panel.", ayuda=f"JSON inválido: {e}") from e


def _mostrar_ganchos(manifiesto: dict, ruta_guion: Path | None) -> None:
    clips = manifiesto["clips"]
    consola.print(f"\n[bold]🎣 Ganchos de «{manifiesto['titulo']}»[/] · {len(clips)} clip(s)\n")
    for clip in clips:
        consola.print(
            f" [bold cyan]{clip['numero']}[/]  [bold]{clip['texto']}[/]  [dim]({clip['estilo']})[/]"
        )
        consola.print(f"    [dim]{clip['segundos']} s · {_ruta_amigable(Path(clip['archivo']))}[/]")
    if ruta_guion:
        consola.print(
            f"\n   Para dejar uno fijo: [bold]./tpi ganchos {ruta_guion.name} --elegir N[/]"
            f"\n   Para ver el video con ese gancho: [bold]./tpi crear {ruta_guion.name} --borrador[/]"
        )


def cmd_ganchos(args: argparse.Namespace) -> int:
    """Renderiza los clips de las variantes o cambia el gancho de un guion sin renderizar."""
    from .ganchos import elegir_gancho, idea_desde_guion, renderizar_ganchos
    from .ideas import Idea

    json_activo = _modo_json(args)
    if args.elegir is not None:
        if not args.guion:
            raise ErrorMotor(
                "Para --elegir necesito el guion.",
                ayuda="Ej. ./tpi ganchos guiones/x.yaml --elegir 2",
            )
        ruta = elegir_gancho(args.guion, args.elegir)
        if json_activo:
            _emitir(etapa="resultado", avance=1.0, guion=ruta, elegido=args.elegir)
        else:
            consola.print(f"[green]✅ Gancho {args.elegir} guardado en {_ruta_amigable(ruta)}.[/]")
            consola.print("   El video se recrea con: ./tpi crear " + _ruta_amigable(ruta) + " --borrador")
        return 0

    guion_base = None
    if args.idea_json:
        datos = _json_de(args.idea_json)
        idea = Idea.model_validate(datos.get("idea", datos))
        ruta_guion = None
    elif args.guion:
        from .guion import cargar_guion

        ruta_guion = Path(args.guion)
        guion_base = cargar_guion(ruta_guion)
        idea = idea_desde_guion(guion_base)
    else:
        raise ErrorMotor(
            "Dime qué ganchos probar.",
            ayuda="Ej. ./tpi ganchos guiones/x.yaml --sin-voz   (o usa «Probar ganchos» en el panel)",
        )

    if not json_activo:
        consola.print(f"\n[bold]🎣 Probando {len(idea.ganchos)} gancho(s)[/] en 540×960, sin subtítulos.\n")
    proveedor, voz = _dividir_voz(args.voz)
    sin_voz = args.sin_voz or proveedor == "silencio"
    manifiesto = renderizar_ganchos(
        idea,
        guion_base=guion_base,
        calidad="borrador",
        proveedor=proveedor,
        voz=voz,
        sin_voz=sin_voz,
        progreso=_progreso_json if json_activo else None,
    )
    if json_activo:
        _emitir(etapa="resultado", avance=1.0, titulo=manifiesto["titulo"], clips=manifiesto["clips"])
    _mostrar_ganchos(manifiesto, ruta_guion)
    return 0


def _mostrar_lote(items: list, tema: str | None) -> None:
    """La tabla del lote: qué salió, qué quedó con avisos y qué falló (con su motivo)."""
    from .ideas import ANGULOS, DIFICULTADES

    consola.print(f"\n[bold]🎬 Lote[/]{' de «' + tema + '»' if tema else ''}: "
                  f"{sum(i.ok for i in items)} de {len(items)} video(s) listos.\n")  # fmt: skip
    for n, item in enumerate(items, 1):
        angulo = ANGULOS.get(item.idea.angulo, item.idea.angulo)
        nivel_dif = DIFICULTADES.get(item.idea.dificultad, "")
        guion = f"{item.idea.emoji} {angulo}" + (f" · {nivel_dif}" if nivel_dif else "")
        guion = f"{guion} · {item.idea.titulo}".strip()
        if item.pendiente:
            consola.print(f" [bold]{n}[/]  [yellow]⏳[/] {guion}")
            consola.print(f"    [yellow]{item.error}[/]")
            if item.ayuda:
                consola.print(f"    [dim]{item.ayuda}[/]")
            continue
        if not item.ok:
            consola.print(f" [bold]{n}[/]  [red]❌[/] {guion}")
            consola.print(f"    [red]{item.error}[/]")
            if item.ayuda:
                consola.print(f"    [dim]{item.ayuda}[/]")
            continue
        estado = "[green]✅[/]"
        if item.promesa_incumplida:
            estado = "[yellow]⚠️[/]"
        consola.print(f" [bold]{n}[/]  {estado} {guion}")
        consola.print(
            f"    [bold]Video:[/] {_ruta_amigable(Path(item.video))} · {item.duracion:.1f} s "
            f"(prometidos ≈{item.idea.segundos} s)"
        )
        if item.portada:
            consola.print(f"    [dim]Kit:[/] {_ruta_amigable(Path(item.publicacion))}")
        for pendiente in item.pendientes:
            consola.print(f"    [yellow]⚠️  Por revisar:[/] {pendiente}")
    faltan = [f"{n}. {item.idea.titulo}" for n, item in enumerate(items, 1) if not item.ok]
    if faltan:
        consola.print(
            "\n[yellow]Los que faltan quedan con su tarjeta en el panel[/] (en el panel: Fábrica → «Intentar "
            'solo este»), o en la terminal con el enunciado: ./tpi producir "…"'
        )
    consola.print()


def _ajustes_lote(args: argparse.Namespace, modelo: str, proveedor: str | None, voz: str | None) -> dict:
    """Todo lo que hace falta para repetir el lote exactamente igual al reanudar."""
    return {
        "materia": args.materia,
        "nivel": args.nivel,
        "dificultad": args.dificultad,
        "modelo": modelo,
        "calidad": "borrador" if args.borrador else "final",
        "estilo": args.estilo,
        "proveedor": proveedor,
        "voz": voz,
        "velocidad": args.velocidad,
        "subtitulos": not args.sin_subtitulos,
        "sincronizar": args.sincronizar,
        "revisar_con_ia": not args.sin_revision,
        "con_kit": not args.sin_kit,
    }


def _producir_desde_ajustes(ajustes: dict) -> dict:
    return {
        "materia": ajustes.get("materia"),
        "nivel": ajustes.get("nivel"),
        "dificultad": ajustes.get("dificultad"),
        "modelo": ajustes.get("modelo"),
        "calidad": ajustes.get("calidad") or "final",
        "estilo": ajustes.get("estilo"),
        "proveedor": ajustes.get("proveedor"),
        "voz": ajustes.get("voz"),
        "velocidad": ajustes.get("velocidad"),
        "subtitulos": bool(ajustes.get("subtitulos", True)),
        "sincronizar": ajustes.get("sincronizar") or "auto",
        "revisar_con_ia": bool(ajustes.get("revisar_con_ia", True)),
        "con_kit": bool(ajustes.get("con_kit", True)),
    }


def _pedir_ideas(
    proponer: Any, *, tema: str, ajustes: dict, espera: float, avisar, lote_id: str
) -> list[Any] | None:
    """Pide las 3 ideas y espera a la IA con la misma secuencia que los videos."""
    from . import cola
    from .ia import MODELO_POR_DEFECTO
    from .lote import espera_del_intento, hora_en, texto_espera

    intento = 0
    while True:
        intento += 1
        try:
            return proponer(
                tema=tema,
                materia=ajustes.get("materia"),
                nivel=ajustes.get("nivel"),
                dificultad=ajustes.get("dificultad"),
                modelo=ajustes.get("modelo") or MODELO_POR_DEFECTO,
                avisar=avisar,
            )
        except ErrorMotor as e:
            if not e.transitorio:
                cola.actualizar_lote(lote_id, estado="fallo", fase="fallo", error=e.mensaje, ayuda=e.ayuda)
                raise
            if espera <= 0:
                cola.actualizar_lote(
                    lote_id,
                    estado="pendiente_ia",
                    fase="esperando_ia",
                    error=e.mensaje,
                    ayuda=e.ayuda,
                    intentos=intento,
                )
                return None
            segundos = espera_del_intento(intento, espera)
            cola.actualizar_lote(
                lote_id,
                estado="pendiente_ia",
                fase="esperando_ia",
                error=e.mensaje,
                ayuda=e.ayuda,
                intentos=intento,
                proximo_intento=hora_en(segundos),
            )
            avisar(f"Sin conexión con la IA: reintento en {texto_espera(segundos)}")
            time.sleep(segundos)


def _resultado_lote(
    items: list,
    ideas: list,
    tema: str | None,
    lote_id: str | None,
    json_activo: bool,
    pendiente: bool = False,
) -> None:
    pendiente = pendiente or any(item.pendiente for item in items) or len(items) < len(ideas)
    if json_activo:
        _emitir(
            etapa="resultado",
            avance=1.0,
            tema=tema or "",
            lote=[item.como_dict() for item in items],
            pendiente=pendiente,
            cola_id=lote_id,
        )
    elif pendiente:
        consola.print(
            "\n[yellow]La IA no responde.[/] El lote quedó guardado: se reanuda solo cuando vuelva "
            "(o con ./tpi lote --reanudar).\n"
        )


def _cmd_reanudar(args: argparse.Namespace, *, json_activo: bool, avisar) -> int:
    from . import cola
    from .ideas import Idea, proponer_ideas
    from .lote import producir_lote

    if args.ideas_json:
        raise ErrorMotor("Para reanudar no indiques tema ni ideas; usa --cola-id si quieres elegir un lote.")
    if not cola.tomar_candado():
        if json_activo:
            _emitir(
                etapa="resultado", avance=1.0, lote=[], pendiente=False, cola_id=None,
                detalle="Ya hay un lote en curso.",
            )  # fmt: skip
        else:
            consola.print("[yellow]Ya hay un lote en curso.[/] Espera a que termine.")
        return 0
    try:
        if cola.cargar().get("roto"):
            avisar("La cola anterior estaba dañada y se apartó: esos videos no se pudieron reanudar.")
        if args.video_id is None:
            cola.podar()
        lote = cola.elegir_lote(solo_pendientes=args.solo_pendientes, cola_id=args.cola_id)
        if lote is None or lote.get("estado") == "listo":
            if json_activo:
                _emitir(etapa="resultado", avance=1.0, lote=[], pendiente=False, cola_id=None)
            else:
                consola.print("No hay videos pendientes." if lote is None else "Ese lote ya está listo.")
            return 0

        if args.video_id is not None and not any(video["id"] == args.video_id for video in lote.get("videos", [])):
            raise ErrorMotor("No encuentro ese video en el lote. No se modificó ningún video.")

        ajustes = dict(lote.get("ajustes") or {})
        if lote.get("videos"):
            ideas = [Idea.model_validate(video["idea"]) for video in lote["videos"]]
        else:
            avisar(f"Retomo el lote de «{lote['tema']}»: pido de nuevo las 3 ideas…")
            ideas = _pedir_ideas(
                proponer_ideas,
                tema=str(lote.get("tema") or ""),
                ajustes=ajustes,
                espera=args.espera,
                avisar=avisar,
                lote_id=lote["id"],
            )
            if ideas is None:
                if json_activo:
                    _emitir(
                        etapa="resultado", avance=1.0, tema=lote.get("tema"), lote=[],
                        pendiente=True, cola_id=lote["id"],
                    )  # fmt: skip
                else:
                    consola.print(
                        "\n[yellow]La IA no responde.[/] El lote quedó guardado para cuando vuelva.\n"
                    )
                return 0
            cola.agregar_videos(lote["id"], ideas)

        items = producir_lote(
            ideas,
            **_producir_desde_ajustes(ajustes),
            espera=args.espera,
            cola_id=lote["id"],
            video_id=args.video_id,
            reintentos=None,
            workers=args.workers,
            avisar=avisar,
            progreso=_progreso_json if json_activo else None,
        )
        ideas_del_resultado = ideas
        if args.video_id is not None:
            ideas_del_resultado = [
                idea for idea, video in zip(ideas, lote["videos"], strict=True)
                if video["id"] == args.video_id
            ]
        _resultado_lote(items, ideas_del_resultado, lote.get("tema"), lote["id"], json_activo)
        _mostrar_lote(items, lote.get("tema"))
        return 0
    finally:
        cola.soltar_candado()


def _rutas_de_guiones(tema: str) -> list[Path] | None:
    """Si lo que se pasó como tema es una carpeta o un .yaml, son guiones ya escritos (sin IA)."""
    ruta = Path(tema).expanduser()
    if not ruta.exists():
        return None
    if ruta.is_dir():
        return sorted([*ruta.glob("*.yaml"), *ruta.glob("*.yml")])
    return [ruta]


def _idea_de_guion(guion) -> Any:
    from .ideas import Idea

    return Idea(
        angulo="paso_a_paso",
        titulo=guion.titulo,
        gancho=guion.gancho.texto,
        enunciado=guion.enunciado.texto,
        materia=guion.materia,
        nivel=guion.nivel or "2° medio",
        porque="El guion ya estaba escrito: se salta la redacción con IA.",
        segundos=45,
        emoji=guion.gancho.emoji or "",
        molde=guion.molde or "",
        contenido=guion.contenido,
    )


def _registrar_guiones(guiones: list[tuple[Path, Any]], ajustes: dict, tema: str) -> str:
    """Crea el lote de guiones ya escritos, con su hito de guion: así nunca se le pide nada a la IA."""
    from . import cola

    ideas = [_idea_de_guion(guion) for _, guion in guiones]
    lote_id = cola.nuevo_lote(tema, ajustes, ideas=ideas)
    for (ruta, _), video in zip(guiones, cola.videos_del_lote(lote_id), strict=True):
        cola.hito(
            video["id"],
            "guion",
            {
                "ruta": str(ruta.resolve()),
                "pendientes": [],
                "supuestos": [],
                "rondas": 0,
                "modelo": "",
                "revisado_por_ia": False,
            },
        )
    return lote_id


def encolar_guion(ruta: Path, tema: str | None = None) -> str:
    """Deja un guion aprobado en la cola, con los ajustes de siempre, sin producirlo todavía.

    Lo usa el tablero del panel («Aprobar y enviar a cola»); se lanza después con
    ``tpi lote --reanudar --cola-id <id>``. Devuelve el id del lote.
    """
    from .guion import cargar_guion
    from .ia import MODELO_POR_DEFECTO

    guion = cargar_guion(ruta)
    args = construir_parser().parse_args(["lote", str(ruta)])
    # Sin --voz: la voz por defecto de la marca. No se carga el módulo de voces (ni Manim) en el panel.
    ajustes = _ajustes_lote(args, MODELO_POR_DEFECTO, None, None)
    return _registrar_guiones([(ruta, guion)], ajustes, tema or guion.titulo)


def _cmd_lote_de_guiones(args: argparse.Namespace, rutas: list[Path], json_activo: bool, avisar) -> int:
    """Produce guiones ya escritos (de una carpeta o un archivo) sin pedirle nada a la IA."""
    from . import cola
    from .guion import cargar_guion
    from .ia import MODELO_POR_DEFECTO
    from .lote import producir_lote

    guiones: list[tuple[Path, Any]] = []
    for ruta in rutas:
        try:
            guiones.append((ruta, cargar_guion(ruta)))
        except ErrorMotor as error:
            avisar(f"Salto «{ruta.name}»: {error.mensaje}")
    if not guiones:
        raise ErrorMotor(
            "No encontré guiones en esa ruta.",
            ayuda="Pásame una carpeta con archivos .yaml o el .yaml de un guion.",
        )

    proveedor, voz = _dividir_voz(args.voz)
    ajustes = _ajustes_lote(args, args.modelo or MODELO_POR_DEFECTO, proveedor, voz)
    tema = f"Guiones de {guiones[0][0].parent.name}"
    if args.solo_encolar:
        lote_id = _registrar_guiones(guiones, ajustes, tema)
        if json_activo:
            _emitir(etapa="resultado", avance=1.0, lote=[], pendiente=True, cola_id=lote_id, tema=tema)
        else:
            consola.print(
                f"📥 {len(guiones)} guion{'es' if len(guiones) > 1 else ''} en la cola (lote {lote_id}). "
                f"Para producirlos: ./tpi lote --reanudar --cola-id {lote_id}"
            )
        return 0
    if not cola.tomar_candado():
        raise ErrorMotor(
            "Ya hay un lote en curso.",
            ayuda="Espera a que termine (mira Fábrica) o ciérralo antes de lanzar otro.",
        )
    try:
        if cola.cargar().get("roto"):
            avisar("La cola anterior estaba dañada y se apartó: esos videos no se pudieron reanudar.")
        ideas = [_idea_de_guion(guion) for _, guion in guiones]
        lote_id = _registrar_guiones(guiones, ajustes, tema)
        if not json_activo:
            como = "en paralelo" if args.workers > 1 else "de a uno"
            consola.print(
                f"\n[bold]📦 {len(ideas)} guiones ya escritos[/] · {como} · "
                f"{args.workers} worker{'s' if args.workers > 1 else ''}.\n"
                "   No se llama a la IA para redactar: se usa el .yaml tal como está.\n"
            )
        items = producir_lote(
            ideas,
            **_producir_desde_ajustes(ajustes),
            espera=args.espera,
            cola_id=lote_id,
            reintentos=None,
            workers=args.workers,
            avisar=avisar,
            progreso=_progreso_json if json_activo else None,
        )
    finally:
        cola.soltar_candado()

    _resultado_lote(items, ideas, tema, lote_id, json_activo)
    _mostrar_lote(items, tema)
    if args.abrir:
        for item in items:
            if item.ok:
                _abrir(Path(item.video))
    return 0


def cmd_lote(args: argparse.Namespace) -> int:
    """De un tema, los 3 videos de una pasada: guion revisado + video final + kit de cada idea."""
    from . import cola
    from .ia import MODELO_POR_DEFECTO
    from .ideas import proponer_ideas
    from .lote import ideas_desde_json, producir_lote

    json_activo = _modo_json(args)
    modelo = args.modelo or MODELO_POR_DEFECTO
    tema = " ".join(args.tema).strip() or None

    def avisar(mensaje: str) -> None:
        if json_activo:
            _emitir(etapa="redactando", avance=0.0, detalle=mensaje)
        else:
            consola.print(f"[dim]→ {mensaje}[/dim]")

    if (args.solo_pendientes or args.cola_id) and not args.reanudar:
        raise ErrorMotor("--solo-pendientes y --cola-id van con --reanudar.")
    if args.video_id is not None:
        if not args.video_id:
            raise ErrorMotor("El identificador del video no puede estar vacío.")
        if not (args.reanudar and args.cola_id):
            raise ErrorMotor("Para reintentar un video indica --reanudar y --cola-id.")
    if args.solo_encolar and (args.reanudar or not (tema and _rutas_de_guiones(tema))):
        raise ErrorMotor(
            "--solo-encolar es para guiones ya escritos.",
            ayuda="Ej. ./tpi lote guiones/mi_guion.yaml --solo-encolar",
        )
    if args.reanudar:
        if tema:
            raise ErrorMotor(
                "Para reanudar no indiques tema ni ideas; usa --cola-id si quieres elegir un lote."
            )
        return _cmd_reanudar(args, json_activo=json_activo, avisar=avisar)

    rutas = _rutas_de_guiones(tema) if tema and not args.ideas_json else None
    if rutas is not None:
        return _cmd_lote_de_guiones(args, rutas, json_activo, avisar)

    # El candado va antes de cargar la voz: si ya hay un lote en curso no tiene sentido cargar Manim.
    if not cola.tomar_candado():
        raise ErrorMotor(
            "Ya hay un lote en curso.",
            ayuda="Espera a que termine (mira Fábrica) o ciérralo antes de lanzar otro.",
        )
    try:
        if cola.cargar().get("roto"):
            avisar("La cola anterior estaba dañada y se apartó: esos videos no se pudieron reanudar.")
        # La voz se resuelve recién cuando hay trabajo: así los errores de uso no cargan Manim.
        proveedor, voz = _dividir_voz(args.voz)
        ajustes = _ajustes_lote(args, modelo, proveedor, voz)
        if args.ideas_json:
            ideas = ideas_desde_json(args.ideas_json)
            lote_id = cola.nuevo_lote(tema or ideas[0].titulo, ajustes, ideas=ideas)
        else:
            if not tema:
                raise ErrorMotor(
                    "El lote necesita el tema.",
                    ayuda='Ej. ./tpi lote "Porcentajes"   (o usa el botón «Crear los 3 videos» de Fábrica)',
                )
            lote_id = cola.nuevo_lote(tema, ajustes)
            ideas = _pedir_ideas(
                proponer_ideas,
                tema=tema,
                ajustes=ajustes,
                espera=args.espera,
                avisar=avisar,
                lote_id=lote_id,
            )
            if ideas is None:
                _resultado_lote([], [], tema, lote_id, json_activo, pendiente=True)
                return 0
            cola.agregar_videos(lote_id, ideas)

        if not json_activo:
            consola.print(
                f"\n[bold]📦 Lote de {len(ideas)} videos[/] · de uno en uno, unos {len(ideas) * 3} "
                "minutos.\n   Si una idea falla el lote sigue con las otras; lo que salga queda en salida/."
            )

        items = producir_lote(
            ideas,
            **_producir_desde_ajustes(ajustes),
            espera=args.espera,
            cola_id=lote_id,
            reintentos=None,
            workers=args.workers,
            avisar=avisar,
            progreso=_progreso_json if json_activo else None,
        )
    finally:
        cola.soltar_candado()

    _resultado_lote(items, ideas, tema, lote_id, json_activo)
    _mostrar_lote(items, tema)
    if args.abrir:
        for item in items:
            if item.ok:
                _abrir(Path(item.video))
    return 0


def cmd_temas(args: argparse.Namespace) -> int:
    from .config import cargar_marca
    from .temas import listar_temas, temas_usuario_dir

    actual = cargar_marca().tema
    tabla = Table("Tema (para --tema)", "Nombre", "Descripción", header_style="bold")
    for identificador, tema, propio in listar_temas():
        marca = " ⭐" if identificador == actual else ""
        origen = " (tuyo)" if propio else ""
        estilo = "bold green" if identificador == actual else ""
        tabla.add_row(f"{identificador}{marca}", f"{tema.nombre}{origen}", tema.descripcion, style=estilo)
    consola.print(tabla)
    consola.print("⭐ = el que se usa por defecto (cámbialo con «tema:» en marca.yaml).")
    consola.print("Para un solo video: ./tpi crear guiones/x.yaml --tema pizarra_cuadriculada")
    consola.print("   o escribe «tema: pizarra_cuadriculada» en el guion.")
    consola.print(f"Tus temas propios se guardan en {_ruta_amigable(temas_usuario_dir())}/")
    return 0


def cmd_pilares(args: argparse.Namespace) -> int:
    """Lista los seis pilares de contenido. Solo lectura: no escribe ni programa nada."""
    from .pilares import cargar_pilares

    pilares = cargar_pilares()
    if args.json:
        sys.stdout.write(
            json.dumps(
                {clave: p.model_dump(mode="json") for clave, p in pilares.items()},
                ensure_ascii=False,
                indent=2,
            )
            + "\n"
        )
        return 0

    for p in pilares.values():
        consola.print(f"\n[bold]{p.id}[/] · {p.rotulo}   [{p.hex}]■[/] {p.hex}")
        familia = f" · familia {p.familia}" if p.familia else ""
        consola.print(
            f"   [bold]Instagram[/]  {p.molde} → {p.instagram.tema}{familia}: {p.instagram.descripcion}"
        )
        consola.print(
            f"   [bold]TikTok[/]     {p.tiktok.pizarra} · acento {p.tiktok.acento}: "
            f"{p.tiktok.descripcion}"
        )
        consola.print(f"   [bold]Meta[/]       {p.objetivo} KPI: {p.kpi}")
    consola.print("\nIG usa el tema del molde; TikTok mantiene pizarra_acrilica con el acento del pilar.")

    if args.parametros:
        conductas = Table("Pilar", "Red", "Parámetros", header_style="bold")
        for p in pilares.values():
            for red, formato in (("instagram", p.instagram), ("tiktok", p.tiktok)):
                valores = formato.parametros.model_dump(exclude_defaults=True)
                if valores:
                    conductas.add_row(p.id, red, ", ".join(f"{k}={v}" for k, v in valores.items()))
        consola.print(conductas)
        consola.print(
            "Son datos editoriales: el horario de ámbar no se convierte en cron ni en publicación automática."
        )

    consola.print("Para la versión completa en JSON: ./tpi pilares --json")
    return 0


def cmd_emojis(args: argparse.Namespace) -> int:
    from .emojis import EMOJIS, stickers_dir

    columnas = 4
    tabla = Table(*(["Emoji", "Nombre"] * columnas), header_style="bold", box=None, padding=(0, 1))
    items = list(EMOJIS.items())
    for i in range(0, len(items), columnas):
        fila: list[str] = []
        for emoji, nombre in items[i : i + columnas]:
            fila += [emoji, nombre]
        tabla.add_row(*fila)
    consola.print(tabla)
    propios = sorted(p.stem for p in stickers_dir().glob("*.png")) if stickers_dir().exists() else []
    if propios:
        consola.print(f"\n[bold]Tus stickers:[/] {', '.join(propios)}")
    consola.print(
        '\nEn el guion: [bold]emoji: "🤯"[/] o [bold]emoji: explota[/] (en gancho, pasos, resultado, reto…).'
    )
    consola.print(
        f"Tus propias imágenes: guarda un PNG con fondo transparente en {_ruta_amigable(stickers_dir())}/ "
        "y usa su nombre (ej. emoji: mascota)."
    )
    return 0


def cmd_vista_previa(args: argparse.Namespace) -> int:
    from .vista_previa import crear_vista_previa

    json_activo = _modo_json(args)
    # Sin --progreso-json: un aviso que no hace nada (así Manim no dibuja sus barras bajo el «Creando…»)
    progreso = _progreso_json if json_activo else (lambda etapa, avance, detalle: None)
    with consola.status("Creando 3 cuadros de muestra (unos segundos)…"):
        cuadros = crear_vista_previa(
            args.tema, progreso=progreso, forzar=args.forzar, guion=Path(args.guion) if args.guion else None
        )
    if json_activo:
        _emitir(etapa="resultado", avance=1.0, cuadros=cuadros)
    consola.print("[green bold]✅ Vista previa lista:[/]")
    for cuadro in cuadros:
        consola.print(f'   open "{_ruta_amigable(cuadro)}"')
    if args.abrir:
        for cuadro in cuadros:
            _abrir(cuadro)
    return 0


def cmd_podar(args: argparse.Namespace) -> int:
    from .mantenimiento import podar_temporales

    if args.dias < 0 or args.max_mb < 0:
        raise ErrorMotor(
            "Los días y los MB no pueden ser negativos.",
            ayuda="Ej. ./tpi podar --dias 7 --max-mb 500",
        )
    vista = podar_temporales(dias=args.dias, max_tamano_mb=args.max_mb, aplicar=False)
    if not vista.archivos:
        consola.print("[green]No hay nada que podar:[/] las cachés temporales están al día.")
        return 0
    megas = vista.bytes / (1024 * 1024)
    consola.print(f"\n[bold]🧹 {len(vista.archivos)} archivo(s) temporales[/] · {megas:.1f} MB")
    consola.print("   Son dibujos 3D, audios de voz, borradores de vista previa y trozos de animación: todo se puede volver a generar.")
    if not args.si:
        try:
            respuesta = input("¿Los borro? [s/N] ").strip().lower()
        except EOFError:
            respuesta = ""
        if respuesta not in ("s", "si", "sí"):
            consola.print("No borré nada.")
            return 0
    hecha = podar_temporales(dias=args.dias, max_tamano_mb=args.max_mb)
    liberados = hecha.bytes / (1024 * 1024)
    consola.print(f"[green]✅ Liberé {liberados:.1f} MB[/] en {len(hecha.archivos)} archivo(s).")
    return 0


def cmd_publicar(args: argparse.Namespace) -> int:
    from .publicar import crear_kit

    json_activo = _modo_json(args)

    def avisar(mensaje: str, estado=None) -> None:
        if json_activo:
            _emitir(etapa="publicando", avance=0.0, detalle=mensaje)
        if estado is not None:
            estado.update(mensaje)

    with consola.status("Preparando el kit de publicación…") as estado:
        kit = crear_kit(
            Path(args.video),
            con_ia=not args.sin_ia,
            modelo=args.modelo,
            avisar=lambda m: avisar(m, estado),
            con_carrusel=getattr(args, "carrusel", False),
        )
    if json_activo:
        _emitir(etapa="resultado", avance=1.0, portada=kit.portada, archivo=kit.archivo, con_ia=kit.con_ia,
                aviso=kit.aviso, **kit.textos.model_dump())  # fmt: skip
    t = kit.textos
    consola.print(
        f"[green bold]✅ Kit de publicación listo[/] ({'escrito con IA' if kit.con_ia else 'plantilla'})"
    )
    if kit.aviso:
        consola.print(f"   [yellow]{kit.aviso}[/]")
    consola.print(f"\n[bold]YouTube Shorts · título:[/] {t.titulo_youtube}\n{t.descripcion_youtube}")
    consola.print(f"\n[bold]TikTok:[/] {t.texto_tiktok}")
    consola.print(f"\n[bold]Instagram Reels:[/] {t.texto_instagram}")
    consola.print(f"\n[bold]Hashtags:[/] {' '.join(t.hashtags)}")
    consola.print(f'\n   Portada: open "{_ruta_amigable(kit.portada)}"')
    consola.print(f'   Todo junto para copiar: open -e "{_ruta_amigable(kit.archivo)}"')
    return 0


def cmd_auditar(args: argparse.Namespace) -> int:
    from .auditoria import auditar_video

    res = auditar_video(Path(args.entrada), muestras=args.cuadros)
    w, h = res.resolucion
    consola.print(
        f"🔍 Auditoría post-render: [bold]{_ruta_amigable(res.video)}[/]\n"
        f"   Técnica: {w}×{h} @ {res.fps} fps · video {res.duracion_video:.2f}s / audio {res.duracion_audio:.2f}s "
        f"(desfase {res.desfase:.3f}s) · {res.cuadros_revisados} cuadros revisados"
    )
    if not res.hallazgos:
        consola.print("[green bold]✅ Sin hallazgos contra las lecciones aplicables.[/]")
        return 0
    for h_item in res.hallazgos:
        color = "red" if h_item.nivel == "error" else "yellow"
        icono = "✖" if h_item.nivel == "error" else "⚠"
        consola.print(f"   [{color}]{icono} [{h_item.leccion}] {h_item.mensaje}[/]")
    return 0 if res.ok else 1


def cmd_validar_lote(args: argparse.Namespace) -> int:
    from .blindaje import validar_lote_guiones
    from .entorno import raiz_proyecto

    guiones_dir = raiz_proyecto() / "guiones"
    salida_dir = raiz_proyecto() / "salida"
    resultados = validar_lote_guiones(
        guiones_dir,
        salida_dir=salida_dir,
        patron=args.solo,
    )
    if not resultados:
        consola.print("[yellow]No se encontraron guiones con ese filtro.[/]")
        return 0

    con_errores = [r for r in resultados if r.errores]
    con_avisos = [r for r in resultados if r.avisos]
    stale = [r for r in resultados if r.mp4_desactualizado]

    consola.print(
        f"🛡  Blindaje de lote: [bold]{len(resultados)}[/] guiones · "
        f"[red]{len(con_errores)} con errores[/] · "
        f"[yellow]{len(con_avisos)} con avisos[/] · "
        f"[cyan]{len(stale)} MP4 desactualizados[/]"
    )
    for r in resultados:
        if not r.errores and not r.avisos:
            continue
        consola.print(f" • {r.ruta.name}", markup=False)
        for e in r.errores:
            consola.print(f"    ✖ {e}", style="red", markup=False)
        for a in r.avisos:
            consola.print(f"    ⚠ {a}", style="yellow", markup=False)

    if con_errores:
        return 1
    if args.estricto and con_avisos:
        return 1
    return 0


def cmd_asesorar(args: argparse.Namespace) -> int:
    from rich.table import Table

    from . import ia
    from .asesor_visual import aplicar_decisiones, asesorar_guion

    ruta = Path(args.guion)
    if not ruta.exists():
        raise ErrorMotor(f"No encontré el guion: {ruta}")

    usar_ia = not args.sin_ia
    if usar_ia and not ia.obtener_clave():
        consola.print("[yellow]ℹ Sin GEMINI_API_KEY activa: ejecutando diagnóstico visual local (--sin-ia).[/]")
        usar_ia = False

    res = asesorar_guion(
        ruta,
        usar_ia=usar_ia,
        modelo=args.modelo or ia.MODELO_POR_DEFECTO,
        avisar=lambda msg, _m: consola.print(f"[yellow]↻ {msg}[/]"),
    )
    modo_txt = f"IA ({res.modelo})" if res.usado_ia else "Diagnóstico local"
    consola.print(
        f"🎨 Asesor Visual [{modo_txt}]: [bold]{_ruta_amigable(res.ruta_guion)}[/] · "
        f"Puntaje: [bold cyan]{res.puntaje_visual}/100[/]\n"
        f"   Resumen: {res.resumen}\n"
        f"   Espacio 9:16: {res.aprovechamiento_espacio}"
    )
    if res.decisiones:
        tabla = Table(show_header=True, header_style="bold magenta")
        tabla.add_column("Escena", style="cyan", no_wrap=True)
        tabla.add_column("Acción", style="bold")
        tabla.add_column("Motivo y propuesta")
        for d in res.decisiones:
            extra = ""
            if d.visual is not None:
                extra = f" → {d.visual.tipo}" + (f" ({d.visual.funcion}, {d.visual.rango})" if d.visual.funcion else "")
            elif d.nuevo_tex:
                extra = f" → tex: {d.nuevo_tex}"
            tabla.add_row(d.escena, d.accion, f"{d.motivo}{extra}")
        consola.print(tabla)
        if args.aplicar:
            n = aplicar_decisiones(ruta, res.decisiones)
            consola.print(f"[green bold]✅ {n} ajuste(s) aplicados y validados en {_ruta_amigable(ruta)}.[/]")
        else:
            consola.print("[dim]Para aplicar estos ajustes automáticamente al YAML, agrega --aplicar.[/]")
    else:
        consola.print("[green bold]✅ Todas las escenas están bien enfocadas y sincronizadas con el relato.[/]")
    return 0


def cmd_asesorar_gancho(args: argparse.Namespace) -> int:
    from rich.table import Table

    from . import ia
    from .asesor_gancho import aplicar_gancho, asesorar_gancho

    ruta = Path(args.guion)
    if not ruta.exists():
        raise ErrorMotor(f"No encontré el guion: {ruta}")

    usar_ia = not args.sin_ia
    if usar_ia and not ia.obtener_clave():
        consola.print("[yellow]ℹ Sin GEMINI_API_KEY activa: ejecutando Asesor de Gancho local (--sin-ia).[/]")
        usar_ia = False

    res = asesorar_gancho(
        ruta,
        usar_ia=usar_ia,
        renderizar_preview=not args.sin_preview,
        modelo=args.modelo or ia.MODELO_POR_DEFECTO,
        avisar=lambda msg, _m: consola.print(f"[yellow]↻ {msg}[/]"),
    )
    modo_txt = f"IA ({res.modelo})" if res.usado_ia else "Diagnóstico local"
    consola.print(
        f"🎯 Asesor de Gancho 0-3 s [{modo_txt}]: [bold]{_ruta_amigable(res.ruta_guion)}[/] · "
        f"Test en Mudo: [bold cyan]{res.puntaje_gancho}/100[/]\n"
        f"   Resumen: {res.resumen}"
    )
    if res.test_mudo.observaciones:
        for obs in res.test_mudo.observaciones:
            consola.print(f"   [yellow]• {obs}[/]")
    if res.cuadros:
        consola.print(f"   Cuadros 0-3 s: {', '.join(_ruta_amigable(c) for c in res.cuadros)}")

    tabla = Table(show_header=True, header_style="bold cyan")
    tabla.add_column("#", style="bold")
    tabla.add_column("Ángulo", style="cyan")
    tabla.add_column("Arranque")
    tabla.add_column("Texto / Voz propuesta")
    for idx, v in enumerate(res.variantes, start=1):
        extra = f" · broll={v.broll_archivo}" if v.broll_archivo else ""
        tabla.add_row(str(idx), v.angulo, f"{v.arranque}{extra}", f"{v.texto} | {v.voz}")
    consola.print(tabla)

    if args.aplicar and res.variantes:
        elegido = max(1, min(len(res.variantes), args.elegir)) - 1
        aplicar_gancho(ruta, res.variantes[elegido])
        consola.print(f"[green bold]✅ Gancho #{elegido + 1} ({res.variantes[elegido].angulo}) aplicado a {_ruta_amigable(ruta)}.[/]")
    else:
        consola.print("[dim]Para aplicar una variante al YAML, agrega --aplicar (y --elegir 1|2|3).[/]")
    return 0


def cmd_metricas(args: argparse.Namespace) -> int:
    from .metricas import RegistroMetrica, importar_metricas_desde_json, registrar_metrica, resumen_metricas

    ruta = Path(args.archivo) if args.archivo else None
    if getattr(args, "importar", None):
        n = importar_metricas_desde_json(Path(args.importar), ruta_bitacora=ruta)
        consola.print(f"[green bold]✅ {n} métrica(s) importada(s) desde {_ruta_amigable(Path(args.importar))}.[/]")
        return 0
    if args.resumen:
        r = resumen_metricas(ruta)
        consola.print(
            f"📊 Bitácora: {r['total']} registro(s) · Retención inicial {r['promedio_retencion_inicial']}% · "
            f"Skip {r['promedio_skip_rate']}% · Completado {r['promedio_completado']}% · "
            f"Guardados {r['total_guardados']} · Compartidos {r['total_compartidos']}"
        )
        return 0
    if not args.pareja or not args.tema:
        raise ErrorMotor("Para registrar métricas indica --pareja y --tema (o usa --resumen).")
    destino = registrar_metrica(
        RegistroMetrica(
            pareja=args.pareja,
            tema=args.tema,
            duracion_real=args.duracion,
            gancho=args.gancho or "",
            retencion_inicial=args.retencion,
            skip_rate=args.skip_rate,
            tiempo_promedio=args.tiempo_promedio,
            completado=args.completado,
            guardados=args.guardados,
            compartidos=args.compartidos,
        ),
        ruta=ruta,
    )
    consola.print(f"[green]✅ Métricas guardadas en {_ruta_amigable(destino)}[/]")
    return 0


def cmd_panel(args: argparse.Namespace) -> int:
    import importlib.util

    if importlib.util.find_spec("nicegui") is None:
        raise ErrorMotor(
            "Falta instalar el panel de control.",
            ayuda="Ejecuta ./scripts/instalar_mac.sh (instala lo nuevo y no toca lo que ya tienes).",
        )
    from .panel import iniciar

    iniciar(puerto=args.puerto, abrir=not args.no_abrir)
    return 0


def cmd_icono(args: argparse.Namespace) -> int:
    from .icono import crear_icono, es_mac

    icono = crear_icono(mostrar=not args.sin_mostrar)
    consola.print(f"[green bold]✅ Ícono listo:[/] {icono.ruta}")
    if icono.con_imagen:
        consola.print("   Es el cuadrado azul con el engranaje amarillo y el ▶ rojo.")
    elif es_mac():
        consola.print("   (No pude ponerle la imagen de tu marca: se ve como un documento de la Terminal.)")
    if icono.mostrado:
        consola.print(
            "   Se abrió una ventana de Finder con el ícono marcado: doble clic en él para abrir el panel."
        )
    else:
        consola.print("   Doble clic en «Panel Tu Profe Industrial» de tu Escritorio para abrir el panel.")
    consola.print("   Tip: arrástralo al lado derecho del Dock (junto a la papelera) y lo abres con un clic.")
    consola.print(
        "   ¿No lo ves en el escritorio? Clic derecho en el escritorio → desmarca «Usar pilas», o en Ajustes "
        "del Sistema → Escritorio y Dock → «Mostrar ítems», marca «En el escritorio»."
    )
    consola.print("   La primera vez el Mac puede preguntar si quieres abrirlo: responde «Abrir».")
    return 0


def cmd_voces(args: argparse.Namespace) -> int:
    if getattr(args, "gemini", False):
        from .voz_gemini import VOCES, VOZ_POR_DEFECTO

        tabla = Table("Voz de Gemini (para --voz)", "Carácter", header_style="bold")
        for nombre, caracter in VOCES.items():
            tabla.add_row(nombre, caracter, style="bold green" if nombre == VOZ_POR_DEFECTO else "")
        consola.print(tabla)
        consola.print(
            "Todas hablan español. Ejemplo: ./tpi crear guiones/x.yaml --voz Kore   "
            "(para siempre: voz.proveedor: gemini y voz.nombre en marca.yaml)"
        )
        return 0
    from .voces import listar_voces_es

    with consola.status("Consultando voces…"):
        voces = listar_voces_es()
    if not args.todas:
        voces = [
            v for v in voces if v["Locale"] in ("es-CL", "es-MX", "es-AR", "es-CO", "es-PE", "es-US", "es-ES")
        ]
    tabla = Table("Voz (para --voz)", "País", "Género", header_style="bold")
    for v in voces:
        estilo = "bold green" if v["Locale"] == "es-CL" else ""
        tabla.add_row(
            v["ShortName"], v["Locale"], "mujer" if v["Gender"] == "Female" else "hombre", style=estilo
        )
    consola.print(tabla)
    consola.print(
        "Ejemplo: ./tpi crear guiones/x.yaml --voz es-CL-CatalinaNeural   (cámbiala para siempre en marca.yaml)"
    )
    return 0


# ------------------------------------------------------------------------------------------


def construir_parser() -> argparse.ArgumentParser:
    from .moldes import MOLDES

    p = argparse.ArgumentParser(
        prog="tpi",
        description="Motor de video de Tu Profe Industrial: guion YAML → video vertical 9:16 con voz y subtítulos.",
    )
    p.add_argument("--version", action="version", version=f"tpi {__version__}")
    p.add_argument("--debug", action="store_true", help="muestra el detalle técnico si algo falla")
    sub = p.add_subparsers(title="comandos", metavar="<comando>")

    s = sub.add_parser("doctor", help="revisa que todo esté instalado")
    s.add_argument("--red", action="store_true", help="también prueba la voz por internet")
    s.add_argument("--progreso-json", action="store_true", help=argparse.SUPPRESS)  # para el panel
    s.set_defaults(func=cmd_doctor)

    s = sub.add_parser("nuevo", help="crea un guion nuevo desde la plantilla")
    s.add_argument("nombre", help="nombre del archivo, ej. plano_inclinado")
    s.add_argument("--materia", choices=["matematica", "fisica", "ingenieria"], default="fisica")
    s.add_argument("--forzar", action="store_true", help="reemplaza si ya existe")
    s.set_defaults(func=cmd_nuevo)

    s = sub.add_parser("revisar", help="revisa un guion sin crear el video")
    s.add_argument("guion", help="ruta al .yaml")
    s.set_defaults(func=cmd_revisar)

    s = sub.add_parser("crear", help="crea el video a partir de un guion")
    s.add_argument("guion", help="ruta al .yaml")
    s.add_argument("--borrador", action="store_true", help="calidad baja y rápida para revisar")
    s.add_argument("--voz", help=AYUDA_VOZ)
    s.add_argument("--velocidad", help="velocidad de la voz, ej. +10%% o -5%%")
    s.add_argument(
        "--piso-lectura",
        type=float,
        help="segundos que cada fórmula queda completa y quieta (0 = el ritmo de hoy)",
    )
    s.add_argument("--sin-subtitulos", action="store_true", help="no quemar subtítulos")
    s.add_argument(
        "--sincronizar",
        choices=["auto", "voz", "whisper", "estimado"],
        default="auto",
        help="de dónde salen los tiempos de los subtítulos (auto = el mejor disponible)",
    )
    s.add_argument("--modelo", default="base", help="modelo de Whisper: tiny, base, small, medium")
    s.add_argument("--salida", help="carpeta de salida (por defecto: salida/)")
    s.add_argument("--tema", help="estilo visual oficial (ver ./tpi temas)")
    s.add_argument(
        "--ambas-redes",
        action="store_true",
        help="renderiza en paralelo Instagram (tema del molde) y TikTok (cuaderno_del_profe) desde un solo YAML",
    )
    s.add_argument("--abrir", action="store_true", help="abre el video al terminar")
    s.add_argument("--kit", action="store_true", help="arma también el kit de publicación (portada y textos)")
    s.add_argument(
        "--asesorar",
        action="store_true",
        help="pasa el Asesor Visual sobre el guion y aplica mejoras antes de renderizar",
    )
    s.add_argument(
        "--carrusel",
        action="store_true",
        help="genera también el carrusel de 9 láminas y el formulario PDF de bolsillo",
    )
    s.add_argument(
        "--musica", choices=["suave", "lofi", "motivado", "sin"],
        help="música de fondo de este video: suave, lofi, motivado o sin; por defecto, la de tu marca",
    )  # fmt: skip
    s.add_argument("--progreso-json", action="store_true", help=argparse.SUPPRESS)  # para el panel
    s.set_defaults(func=cmd_crear)

    s = sub.add_parser("redibujar", help="cambia el dibujo de un paso (la IA lo arma con los datos del ejercicio)")
    s.add_argument("guion", help="ruta al .yaml")
    s.add_argument("--paso", type=int, required=True, help="el número del paso, desde 1")
    s.add_argument("--tipo", required=True, help="el dibujo nuevo, ej. proyectil, grafico, escala, fuerzas")
    s.add_argument("--modelo", default=None, help="modelo de Gemini (por defecto gemini-3.8-flash)")
    s.add_argument("--progreso-json", action="store_true", help=argparse.SUPPRESS)  # para el panel
    s.set_defaults(func=cmd_redibujar)

    s = sub.add_parser("subtitular", help="subtítulos estilo CapCut para cualquier video (usa Whisper)")
    s.add_argument("video", help="ruta al video")
    s.add_argument(
        "--texto", help="archivo .txt con el texto exacto que se dice (opcional, mejora la precisión)"
    )
    s.add_argument("--modelo", default="base", help="modelo de Whisper: tiny, base, small, medium")
    s.add_argument("--salida", help="carpeta de salida (por defecto: salida/subtitulados/)")
    s.add_argument("--tema", help="usa la letra y colores de subtítulos de este tema (ver ./tpi temas)")
    s.add_argument("--abrir", action="store_true", help="abre el video al terminar")
    s.set_defaults(func=cmd_subtitular)

    s = sub.add_parser(
        "redactar", help="escribe un guion con IA a partir de un enunciado (texto, foto o PDF)"
    )
    s.add_argument(
        "enunciado",
        nargs="+",
        help="el enunciado (mejor entre comillas) o un archivo .txt, .jpg, .png, .heic o .pdf",
    )
    s.add_argument(
        "--materia", choices=["matematica", "fisica", "ingenieria"], help="opcional: la IA la deduce"
    )
    s.add_argument("--nivel", help='opcional, ej. "1° medio" o "2° año ingeniería"')
    s.add_argument(
        "--carrera",
        choices=["industrial", "electrica", "obras_civiles"],
        help="opcional, para la universidad: la carrera de la malla",
    )
    s.add_argument("--nombre", help="nombre del archivo del guion (por defecto, a partir del título)")
    s.add_argument("--modelo", default=None, help="modelo de Gemini (por defecto gemini-3.8-flash)")
    s.add_argument("--forzar", action="store_true", help="reemplaza el guion si ya existe")
    s.add_argument(
        "--sin-revision", action="store_true", help="no pedir la segunda revisión a la IA (más rápido)"
    )
    s.add_argument("--molde", choices=list(MOLDES), help="molde narrativo: tres_errores, mito_realidad, reto…")
    s.add_argument("--crear", action="store_true", help="crea también el video borrador al terminar")
    s.add_argument("--abrir", action="store_true", help="con --crear: abre el video al terminar")
    s.add_argument("--progreso-json", action="store_true", help=argparse.SUPPRESS)  # para el panel
    s.add_argument(
        "--contenido-json",
        help='qué enseña (dato, mito, error, ejercicio): JSON o archivo, ej. \'{"intenciones": ["mito"], '
        '"objetivo": "..."}\'',
    )
    s.set_defaults(func=cmd_redactar)

    s = sub.add_parser(
        "pareja",
        help="un contenido, dos videos: Instagram explicativo y TikTok de impacto (recomendado)",
    )
    s.add_argument(
        "contenido",
        nargs="+",
        help="el contenido o enunciado (mejor entre comillas), o una ruta .txt",
    )
    s.add_argument(
        "--materia", choices=["matematica", "fisica", "ingenieria"], help="opcional: la IA la deduce"
    )
    s.add_argument("--nivel", help='opcional, ej. "2° medio" o "técnico en electricidad"')
    s.add_argument("--nombre", help="nombre base de los dos guiones (por defecto, del título)")
    s.add_argument("--modelo", default=None, help="modelo de Gemini (por defecto gemini-3.8-flash)")
    s.add_argument(
        "--molde",
        help="fuerza el molde narrativo (pov, tres_errores, mito_realidad, nadie_te_enseno, reto, "
        "dato_nocturno); el experto solo completa los metadatos",
    )
    s.add_argument(
        "--solo-forma",
        action="store_true",
        help="no escribe guiones: muestra el molde, la confianza y los ganchos para revisarlos",
    )
    s.add_argument(
        "--parametro",
        action="append",
        metavar="RED.CLAVE=VALOR",
        help="fija una perilla del pilar (ej. tiktok.cuenta_atras=8, instagram.publicar_a_las=21:00);"
        " sin la red va a las dos mitades y le gana a lo que pide el pilar",
    )
    s.add_argument("--forzar", action="store_true", help="reemplaza los guiones si ya existen")
    s.add_argument(
        "--sin-render", action="store_true", help="solo escribe los dos guiones, sin crear los videos"
    )
    s.add_argument("--abrir", action="store_true", help="abre los dos videos al terminar")
    s.add_argument("--progreso-json", action="store_true", help=argparse.SUPPRESS)  # para el panel
    s.set_defaults(func=cmd_pareja)

    s = sub.add_parser(
        "ideas",
        help="la IA propone 3 ideas de video sobre un tema; eliges una y el motor hace el video completo",
    )
    s.add_argument("tema", nargs="*", help='de qué trata, ej. "Teorema de Pitágoras" o "ley de Ohm"')
    s.add_argument(
        "--materia", choices=["matematica", "fisica", "ingenieria"], help="opcional: la IA la deduce"
    )
    s.add_argument("--nivel", help='opcional, ej. "2° medio" o "técnico en electricidad"')
    s.add_argument(
        "--dificultad",
        choices=["facil", "media", "dificil"],
        help="qué tan hondo llega el ejercicio (por defecto, la IA reparte los 3 niveles)",
    )
    s.add_argument("--modelo", default=None, help="modelo de Gemini (por defecto gemini-3.8-flash)")
    s.add_argument("--evitar", nargs="+", default=[], help="títulos ya vistos, para que salgan otras 3")
    s.add_argument("--elegir", type=int, help="hacer el video de esa idea (1, 2 o 3) sin preguntar")
    s.add_argument("--sin-video", action="store_true", help="solo mostrar las 3 ideas")
    s.add_argument(
        "--sin-revision", action="store_true", help="no pedir la segunda revisión a la IA (más rápido)"
    )
    s.add_argument("--ganchos", action="store_true", help="lista las 3–5 variantes de gancho de cada idea")
    s.add_argument("--borrador", action="store_true", help="crear un borrador rápido en vez del video final")
    s.add_argument("--estilo", help="estilo visual del video, ej. consola_dato (ver ./tpi temas)")
    s.add_argument("--voz", help=AYUDA_VOZ)
    s.add_argument("--sin-kit", action="store_true", help="no armar el kit de publicación")
    s.add_argument("--abrir", action="store_true", help="abre el video al terminar")
    s.add_argument("--progreso-json", action="store_true", help=argparse.SUPPRESS)  # para el panel
    s.add_argument(
        "--contenido-json",
        help='qué enseña (dato, mito, error, ejercicio): JSON o archivo, ej. \'{"intenciones": ["mito"], '
        '"objetivo": "..."}\'',
    )
    s.set_defaults(func=cmd_ideas)

    s = sub.add_parser(
        "producir",
        help="del enunciado al video completo: guion revisado + video final + kit de publicación",
    )
    s.add_argument(
        "enunciado", nargs="+", help="el enunciado (mejor entre comillas), o una ruta .txt/.jpg/.pdf"
    )
    s.add_argument(
        "--materia", choices=["matematica", "fisica", "ingenieria"], help="opcional: la IA la deduce"
    )
    s.add_argument("--nivel", help='opcional, ej. "2° medio" o "técnico en electricidad"')
    s.add_argument(
        "--dificultad",
        choices=["facil", "media", "dificil"],
        help="qué tan hondo llega el ejercicio (por defecto, la IA reparte los 3 niveles)",
    )
    s.add_argument(
        "--gancho",
        help="gancho de la idea elegida: el guion lo mantiene en vez de escribir otro (lo usa el panel)",
    )
    s.add_argument("--molde", choices=list(MOLDES), help="molde narrativo del guion (ver ./tpi ideas)")
    s.add_argument("--gancho-json", help=argparse.SUPPRESS)  # la variante elegida, desde el panel
    s.add_argument("--ganchos-json", help=argparse.SUPPRESS)  # todas las variantes, desde el panel
    s.add_argument(
        "--titulo", help="título de la idea elegida, para que el guion siga esa línea (lo usa el panel)"
    )
    s.add_argument(
        "--segundos",
        type=int,
        help="duración prometida al elegir la idea: el guion se achica para cumplirla (lo usa el panel)",
    )
    s.add_argument("--modelo", default=None, help="modelo de Gemini (por defecto gemini-3.8-flash)")
    s.add_argument("--nombre", help="nombre del archivo del guion")
    s.add_argument("--forzar", action="store_true", help="reemplaza el guion si ya existe")
    s.add_argument(
        "--sin-revision", action="store_true", help="no pedir la segunda revisión a la IA (más rápido)"
    )
    s.add_argument("--borrador", action="store_true", help="crea un borrador rápido en vez del video final")
    s.add_argument("--estilo", help="estilo visual del video, ej. consola_dato (ver ./tpi temas)")
    s.add_argument("--voz", help=AYUDA_VOZ)
    s.add_argument("--velocidad", help="velocidad de la voz, ej. +10%% o -5%%")
    s.add_argument(
        "--piso-lectura",
        type=float,
        help="segundos que cada fórmula queda completa y quieta (0 = el ritmo de hoy)",
    )
    s.add_argument("--sin-subtitulos", action="store_true", help="no quemar subtítulos")
    s.add_argument(
        "--sincronizar",
        choices=["auto", "voz", "whisper", "estimado"],
        default="auto",
        help="de dónde salen los tiempos de los subtítulos (auto = el mejor disponible)",
    )
    s.add_argument("--sin-kit", action="store_true", help="no armar el kit de publicación")
    s.add_argument("--abrir", action="store_true", help="abre el video al terminar")
    s.add_argument("--progreso-json", action="store_true", help=argparse.SUPPRESS)  # para el panel
    s.add_argument(
        "--contenido-json",
        help='qué enseña (dato, mito, error, ejercicio): JSON o archivo, ej. \'{"intenciones": ["mito"], '
        '"objetivo": "..."}\'',
    )
    s.set_defaults(func=cmd_producir)

    s = sub.add_parser(
        "ganchos",
        help="prueba clips cortos de cada gancho y elige el mejor antes del video completo",
    )
    s.add_argument("guion", nargs="?", help="el .yaml del guion (opcional si usas --idea-json)")
    s.add_argument("--idea-json", help=argparse.SUPPRESS)  # la idea completa, desde el panel
    s.add_argument("--elegir", type=int, help="deja ese gancho en el guion sin renderizar")
    s.add_argument("--sin-voz", action="store_true", help="clips sin voz (más rápidos)")
    s.add_argument("--borrador", action="store_true", help="clips rápidos en 540×960 (ya sale así)")
    s.add_argument("--voz", help=AYUDA_VOZ)
    s.add_argument("--progreso-json", action="store_true", help=argparse.SUPPRESS)
    s.set_defaults(func=cmd_ganchos)

    s = sub.add_parser(
        "lote",
        help="de un tema, los 3 videos de una pasada: guion + video final + kit de cada idea",
    )
    s.add_argument("tema", nargs="*", help='el tema (mejor entre comillas), ej. "Porcentajes"')
    s.add_argument(
        "--materia", choices=["matematica", "fisica", "ingenieria"], help="opcional: la IA la deduce"
    )
    s.add_argument("--nivel", help='opcional, ej. "2° medio" o "técnico en electricidad"')
    s.add_argument(
        "--dificultad",
        choices=["facil", "media", "dificil"],
        help="qué tan hondo llega el ejercicio (por defecto, la IA reparte los 3 niveles)",
    )
    s.add_argument("--modelo", default=None, help="modelo de Gemini (por defecto gemini-3.8-flash)")
    s.add_argument("--evitar", nargs="+", default=[], help="títulos ya vistos, para que salgan otras 3")
    s.add_argument(
        "--reanudar",
        action="store_true",
        help="sigue el lote que quedó pendiente en la cola (usa los ajustes guardados)",
    )
    s.add_argument("--solo-pendientes", action="store_true", help=argparse.SUPPRESS)  # para el panel
    s.add_argument("--cola-id", help=argparse.SUPPRESS)  # para el panel
    s.add_argument("--video-id", help=argparse.SUPPRESS)
    s.add_argument(
        "--workers",
        type=int,
        default=1,
        help="cuántos videos a la vez (por defecto 1: de uno en uno; ej. 2 usa dos núcleos)",
    )
    s.add_argument(
        "--espera",
        type=float,
        default=60.0,
        help=(
            "segundos de la primera espera si Gemini está saturado; luego 2 min, 5 min y cada 5 min "
            "(0 = dejar pendiente sin esperar)"
        ),
    )
    s.add_argument("--borrador", action="store_true", help="los 3 como borradores rápidos (en vez del final)")
    s.add_argument("--estilo", help="estilo visual de los videos, ej. consola_dato (ver ./tpi temas)")
    s.add_argument("--voz", help=AYUDA_VOZ)
    s.add_argument("--velocidad", help="velocidad de la voz, ej. +10%% o -5%%")
    s.add_argument("--sin-subtitulos", action="store_true", help="no quemar subtítulos")
    s.add_argument(
        "--sincronizar",
        choices=["auto", "voz", "whisper", "estimado"],
        default="auto",
        help="de dónde salen los tiempos de los subtítulos (auto = el mejor disponible)",
    )
    s.add_argument("--sin-revision", action="store_true", help="no pedir la segunda revisión a la IA")
    s.add_argument("--sin-kit", action="store_true", help="no armar el kit de publicación")
    s.add_argument("--abrir", action="store_true", help="abre los videos al terminar")
    s.add_argument(
        "--solo-encolar",
        action="store_true",
        help="con guiones .yaml: los deja en la cola sin producirlos (se lanzan después con --reanudar)",
    )
    s.add_argument("--ideas-json", help=argparse.SUPPRESS)  # el panel ya tiene las 3 ideas en pantalla
    s.add_argument("--progreso-json", action="store_true", help=argparse.SUPPRESS)  # para el panel
    s.set_defaults(func=cmd_lote)

    s = sub.add_parser(
        "completar-niveles",
        help="escribe con IA los guiones que faltan para que cada nivel tenga las 3 materias",
    )
    s.add_argument("--publico", choices=["media", "universidad", "todos"], default="todos")
    s.add_argument("--nivel", help='solo este nivel, ej. "2° año ingeniería"')
    s.add_argument("--materia", choices=["matematica", "fisica", "ingenieria"], help="solo esta materia")
    s.add_argument("--maximo", type=int, default=3, help="cuántos escribir de una vez (cada uno usa Gemini)")
    s.add_argument("--simular", action="store_true", help="solo muestra lo que escribiría")
    s.add_argument("--progreso-json", action="store_true", help=argparse.SUPPRESS)  # para el panel
    s.set_defaults(func=cmd_completar_niveles)

    s = sub.add_parser("clave", help="guarda tu clave de Gemini (para redactar con IA)")
    s.add_argument("--sin-probar", action="store_true", help="guardar sin probarla por internet")
    s.set_defaults(func=cmd_clave)

    s = sub.add_parser(
        "cuota",
        help="qué modelos de Gemini tienen cupo gratuito hoy (gasta 4 llamadas mínimas)",
    )
    s.set_defaults(func=cmd_cuota)

    s = sub.add_parser("voces", help="lista las voces en español")
    s.add_argument("--todas", action="store_true", help="todos los países de habla hispana")
    s.add_argument("--gemini", action="store_true", help="las voces de Gemini (las más naturales)")
    s.set_defaults(func=cmd_voces)

    s = sub.add_parser("temas", help="lista los estilos visuales (Hoja de desarrollo, Pizarra nocturna…)")
    s.set_defaults(func=cmd_temas)

    s = sub.add_parser(
        "pilares",
        help="lista los 6 pilares de contenido (color, IG, TikTok, objetivo, KPI) — solo lectura",
    )
    s.add_argument("--json", action="store_true", help="salida completa en JSON")
    s.add_argument(
        "--parametros", action="store_true", help="muestra las conductas declaradas por pilar y red"
    )
    s.set_defaults(func=cmd_pilares)

    s = sub.add_parser("emojis", help="lista los emojis 3D que puedes usar en los guiones")
    s.set_defaults(func=cmd_emojis)

    s = sub.add_parser("panel", help="abre el panel de control en el navegador (solo en este Mac)")
    s.add_argument("--puerto", type=int, default=8765, help="puerto local (por defecto 8765)")
    s.add_argument("--no-abrir", action="store_true", help="no abrir el navegador automáticamente")
    s.set_defaults(func=cmd_panel)

    s = sub.add_parser("icono", help="crea el ícono del panel en el Escritorio y te lo muestra en Finder")
    s.add_argument("--sin-mostrar", action="store_true", help="no abrir Finder (lo usa el instalador)")
    s.set_defaults(func=cmd_icono)

    s = sub.add_parser("publicar", help="kit para publicar: portada + título, descripción y hashtags")
    s.add_argument("video", help="el video (.mp4), su carpeta en salida/ o el guion (.yaml)")
    s.add_argument("--sin-ia", action="store_true", help="textos con plantilla, sin usar Gemini")
    s.add_argument("--modelo", default=None, help="modelo de Gemini (por defecto gemini-3.8-flash)")
    s.add_argument(
        "--carrusel",
        action="store_true",
        help="incluye carrusel de 9 láminas, hoja completa y formulario PDF",
    )
    s.add_argument("--progreso-json", action="store_true", help=argparse.SUPPRESS)
    s.set_defaults(func=cmd_publicar)

    s = sub.add_parser("auditar", help="audita un MP4 terminado, portada y guion contra las lecciones aprendidas")
    s.add_argument("entrada", help="ruta al .mp4, carpeta en salida/ o guion .yaml")
    s.add_argument("--cuadros", type=int, default=8, help="cuadros clave a extraer del MP4 (por defecto 8)")
    s.set_defaults(func=cmd_auditar)

    s = sub.add_parser(
        "asesorar",
        help="asesor visual IA: sincroniza gráficas con el relato, valida LaTeX y audita espacio 9:16 por escena",
    )
    s.add_argument("guion", help="ruta al archivo .yaml del guion")
    s.add_argument("--aplicar", action="store_true", help="aplica automáticamente los ajustes sugeridos al .yaml")
    s.add_argument("--sin-ia", action="store_true", help="usa solo el diagnóstico determinista local sin llamar a Gemini")
    s.add_argument("--modelo", default="", help="modelo de Gemini a usar (por defecto gemini-3.8-flash con respaldo)")
    s.set_defaults(func=cmd_asesorar)

    s = sub.add_parser(
        "asesorar-gancho",
        help="propone 3 ganchos 0-3 s, previsualiza y ejecuta Test en Mudo con Gemini Vision",
    )
    s.add_argument("guion", help="ruta al archivo .yaml del guion")
    s.add_argument("--aplicar", action="store_true", help="aplica el gancho elegido al .yaml")
    s.add_argument("--elegir", type=int, default=1, help="índice de variante a aplicar (1, 2 o 3)")
    s.add_argument("--sin-ia", action="store_true", help="ejecuta diagnóstico y propuestas deterministas sin Gemini")
    s.add_argument("--sin-preview", action="store_true", help="omite el render rápido de 3 s en borrador")
    s.add_argument("--modelo", default="", help="modelo de Gemini a usar")
    s.set_defaults(func=cmd_asesorar_gancho)

    s = sub.add_parser("metricas", help="registra o resume la bitácora a 48 h por pareja")
    s.add_argument("--pareja", help="identificador de pareja, ej. P1, P6")
    s.add_argument("--tema", help="tema o título del video")
    s.add_argument("--duracion", type=float, default=0.0, help="duración real en segundos")
    s.add_argument("--gancho", default="", help="gancho usado (ver ./tpi ganchos)")
    s.add_argument("--retencion", type=float, default=0.0, help="retención inicial en %%")
    s.add_argument("--skip-rate", type=float, default=0.0, help="skip rate inicial en %%")
    s.add_argument("--tiempo-promedio", type=float, default=0.0, help="tiempo promedio visto en s")
    s.add_argument("--completado", type=float, default=0.0, help="porcentaje de completado")
    s.add_argument("--guardados", type=int, default=0, help="cantidad de guardados")
    s.add_argument("--compartidos", type=int, default=0, help="cantidad de compartidos")
    s.add_argument("--archivo", help="ruta alternativa de CSV (por defecto salida/bitacora_metricas.csv)")
    s.add_argument("--importar", help="importa un JSON exportado desde la Grilla Web a la bitácora")
    s.add_argument("--resumen", action="store_true", help="muestra el resumen acumulado")
    s.set_defaults(func=cmd_metricas)

    def cmd_ab_gancho_wrapper(a: argparse.Namespace) -> int:
        from .gancho_ab import generar_ab_ganchos

        res = generar_ab_ganchos(
            Path(a.guion),
            angulo=a.angulo,
            broll_archivo=a.broll or None,
            usar_ia=not a.sin_ia,
            calidad=a.calidad,
        )
        consola.print(
            f"[green bold]✅ Test A/B listo[/] (corte t={res.t_corte:.2f} s):\n"
            f"   • Variante A: {_ruta_amigable(res.variante_a)}\n"
            f"   • Variante B ({res.angulo_b}): {_ruta_amigable(res.variante_b)}"
        )
        return 0

    s = sub.add_parser("ab-gancho", help="genera Variante B de 0-3 s reutilizando un solo render base")
    s.add_argument("guion", help="ruta al archivo .yaml del guion")
    s.add_argument("--angulo", default="fenomeno", choices=["error", "contraste", "fenomeno"])
    s.add_argument("--broll", default="", help="ruta o nombre en assets/broll/ para usar como gancho B")
    s.add_argument("--calidad", default="borrador", choices=["borrador", "final"])
    s.add_argument("--sin-ia", action="store_true")
    s.set_defaults(func=cmd_ab_gancho_wrapper)

    s = sub.add_parser(
        "podar", help="borra cachés temporales viejos (dibujos 3D, voz, vistas previas y trozos de Manim)"
    )
    s.add_argument("--dias", type=int, default=7, help="edad mínima para borrar (por defecto 7 días)")
    s.add_argument("--max-mb", type=int, default=500, help="cuota de salida/_3d en MB (por defecto 500)")
    s.add_argument("--si", action="store_true", help="borra sin preguntar")
    s.set_defaults(func=cmd_podar)

    s = sub.add_parser(
        "validar-lote",
        help="blindaje pre-exportación: revisa YAMLs, tex:, asesor visual, cancelar: y frescura de MP4",
    )
    s.add_argument("--solo", help="filtrar por subcadena del nombre del archivo (ej. nav, dic28)")
    s.add_argument("--estricto", action="store_true", help="falla con código 1 también si hay avisos")
    s.set_defaults(func=cmd_validar_lote)

    s = sub.add_parser("vista-previa", help="3 cuadros de muestra de un estilo (unos segundos)")
    s.add_argument("--tema", help="estilo (por defecto, el de marca.yaml)")
    s.add_argument(
        "--guion", help="guion del autor que se muestra en los cuadros (por defecto, la plantilla)"
    )
    s.add_argument("--forzar", action="store_true", help="crearla de nuevo aunque no haya cambios")
    s.add_argument("--abrir", action="store_true", help="abre las imágenes al terminar")
    s.add_argument("--progreso-json", action="store_true", help=argparse.SUPPRESS)
    s.set_defaults(func=cmd_vista_previa)
    return p


def main(argv: list[str] | None = None) -> int:
    parser = construir_parser()
    args = parser.parse_args(argv)
    if not hasattr(args, "func"):
        parser.print_help()
        return 0
    silenciar_avisos()  # antes de importar Manim: evita avisos técnicos que no aportan
    try:
        return int(args.func(args) or 0)
    except ErrorMotor as e:
        if _JSON["activo"]:
            _emitir(etapa="error", mensaje=e.mensaje, ayuda=e.ayuda)
        consola.print(f"\n[bold red]✖ {e.mensaje}[/]")
        if e.ayuda:
            consola.print(f"[yellow]→ {e.ayuda}[/]")
        return 1
    except KeyboardInterrupt:
        consola.print("\n[yellow]Cancelado.[/]")
        return 130
    except Exception as e:  # error inesperado: mensaje corto y, con --debug, el detalle
        if _JSON["activo"]:
            _emitir(
                etapa="error", mensaje=f"Error inesperado: {e}", ayuda="Repite; si sigue, avísale a Kiro."
            )
        if args.debug:
            traceback.print_exc()
        consola.print(f"\n[bold red]✖ Error inesperado: {e}[/]")
        consola.print(
            "[yellow]→ Vuelve a ejecutar con --debug (ej. ./tpi --debug crear …) y comparte el mensaje.[/]"
        )
        return 1


if __name__ == "__main__":
    sys.exit(main())
