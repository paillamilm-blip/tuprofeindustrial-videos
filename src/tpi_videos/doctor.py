"""Diagnóstico del entorno (``./tpi doctor``): dice qué falta y cómo arreglarlo."""

from __future__ import annotations

import importlib.metadata
import platform
import sys
import tempfile
from dataclasses import dataclass

from . import entorno


@dataclass
class Chequeo:
    nombre: str
    estado: str  # "ok", "falla" u "opcional"
    detalle: str
    ayuda: str | None = None


def _version(paquete: str) -> str | None:
    try:
        return importlib.metadata.version(paquete)
    except importlib.metadata.PackageNotFoundError:
        return None


def _probar_latex() -> tuple[bool, str]:
    from manim import MathTex, tempconfig

    from .tex import plantilla_tex

    with (
        tempfile.TemporaryDirectory() as tmp,
        tempconfig({"media_dir": tmp, "tex_template": plantilla_tex(), "verbosity": "CRITICAL"}),
    ):
        try:
            MathTex(r"t = \sqrt{\frac{2h}{g}}")
            return True, "fórmula de prueba compilada"
        except Exception as e:  # el mensaje real queda en el log de LaTeX
            return False, str(e).splitlines()[0][:120]


def _probar_voz() -> tuple[bool, str]:
    import edge_tts

    try:
        audio = b"".join(
            t["data"]
            for t in edge_tts.Communicate("Hola", "es-CL-LorenzoNeural").stream_sync()
            if t["type"] == "audio"
        )
        return bool(audio), f"voz chilena respondió ({len(audio) // 1024} KB)"
    except Exception as e:
        return False, str(e)[:120]


def _chequear_estilos() -> Chequeo:
    """Audita las 3 capas de temas (oficiales, mis_ajustes y archivo) y los emojis 3D."""
    from .config import cargar_marca
    from .emojis import EMOJIS, EMOJIS_DIR
    from .errores import ErrorMotor
    from .temas import ARCHIVO_DIR, TEMAS_DIR, cargar_tema, temas_usuario_dir

    nombre = "Estilos (3 capas) y emojis"
    marca = cargar_marca()
    try:
        tema = cargar_tema(None, marca)
    except ErrorMotor as e:
        return Chequeo(
            nombre, "falla", e.mensaje, e.ayuda or "Revisa «tema:» en marca.yaml (ver ./tpi temas)."
        )

    oficiales = sorted(p.stem for p in TEMAS_DIR.glob("*.yaml")) if TEMAS_DIR.exists() else []
    propios = sorted(p.stem for p in temas_usuario_dir().glob("*.yaml")) if temas_usuario_dir().exists() else []
    archivados = sorted(p.stem for p in ARCHIVO_DIR.glob("*.yaml")) if ARCHIVO_DIR.exists() else []

    rotos: list[str] = []
    for clave in [*oficiales, *propios, *archivados]:
        try:
            cargar_tema(clave, marca)
        except ErrorMotor as e:
            rotos.append(f"{clave} ({e.mensaje})")
    if rotos:
        return Chequeo(nombre, "falla", f"temas dañados: {', '.join(rotos[:3])}", "Revisa el YAML del tema indicado.")

    faltan = [n for n in EMOJIS.values() if not (EMOJIS_DIR / f"{n}.png").exists()]
    if faltan:
        return Chequeo(
            nombre, "falla", f"faltan {len(faltan)} emojis", "Vuelve a descargar el repo (git pull)."
        )
    detalle_propios = f" ({', '.join(propios)})" if propios else ""
    return Chequeo(
        nombre,
        "ok",
        f"por defecto «{tema.nombre}» · {len(oficiales)} oficiales · "
        f"{len(propios)} propios{detalle_propios} · {len(archivados)} archivados · {len(EMOJIS)} emojis 3D",
    )


def _chequear_grilla_web() -> Chequeo | None:
    """Cruza automáticamente los temas y reglas de grilla-data.ts contra las 3 capas del motor."""
    import os
    import re
    from pathlib import Path

    from .config import cargar_marca
    from .errores import ErrorMotor
    from .temas import cargar_tema

    raiz_web = Path(os.environ.get("TPI_WEB_DIR") or (entorno.raiz_proyecto().parent / "tuprofeindustrial-web"))
    ruta_grilla = raiz_web / "app" / "grilla" / "grilla-data.ts"
    if not ruta_grilla.exists():
        return None

    texto = ruta_grilla.read_text(encoding="utf-8")
    crudos = sorted(set(re.findall(r'theme:\s*"([^"]+)"', texto)))
    claves = sorted({c.split("·")[0].strip() for c in crudos if c.strip()})
    marca = cargar_marca()
    faltantes: list[str] = []
    for clave in claves:
        try:
            cargar_tema(clave, marca)
        except ErrorMotor:
            faltantes.append(clave)
    if faltantes:
        return Chequeo(
            "Blindaje Grilla ↔ Motor",
            "falla",
            f"la grilla pide temas que no existen en ninguna capa: {', '.join(faltantes)}",
            "Créalos en mis_ajustes/temas/ o corrige el nombre en grilla-data.ts.",
        )

    prohibidos = [fr for fr in ("clases particulares", "clases 1 a 1", "tutorías 1 a 1") if fr in texto.lower()]
    if prohibidos:
        return Chequeo(
            "Blindaje Grilla ↔ Motor",
            "falla",
            f"términos prohibidos en grilla-data.ts: {', '.join(prohibidos)}",
            "Usa únicamente «Tutorías personalizadas» (Regla #6 GEMINI.md).",
        )

    # Lección 41: Cero precios públicos en redes (DAYS_DATA, carrusel, historias y cierre de marca)
    patron_tarifa = r"\$\s*\d{1,3}(?:\.\d{3}|k\b)"
    seccion_publica = texto.split("export const QUOTES_WA")[0]
    precios_grilla = re.findall(patron_tarifa, seccion_publica, flags=re.IGNORECASE)
    if precios_grilla:
        return Chequeo(
            "Blindaje Grilla ↔ Motor",
            "falla",
            f"precios públicos detectados en grilla-data.ts: {', '.join(sorted(set(precios_grilla)))}",
            "Mueve los precios exclusivamente a QUOTES_WA / respuestas privadas DM (Lección 41).",
        )

    for nombre_mod in ("carrusel.py", "historias.py"):
        cod = (entorno.PAQUETE / nombre_mod).read_text(encoding="utf-8")
        if re.search(patron_tarifa, cod, flags=re.IGNORECASE) or "Valor:" in cod:
            return Chequeo(
                "Blindaje Grilla ↔ Motor",
                "falla",
                f"precio público detectado en {nombre_mod}",
                "Elimina tarifas comerciales ('$' en miles o 'Valor:') de láminas públicas e historias (Lección 41).",
            )

    cierre_txt = f"{marca.cierre.texto} {marca.cierre.voz}".lower()
    vetadas_cierre = [w for w in ("$", "valor", "whatsapp", "enlace", "link", "escríbeme", "escribeme") if w in cierre_txt]
    if vetadas_cierre:
        return Chequeo(
            "Blindaje Grilla ↔ Motor",
            "falla",
            f"cierre de marca contiene venta directa o link ({', '.join(vetadas_cierre)})",
            "Deja el cierre hablado 100% orgánico: Guardar + Compartir (Lección 41).",
        )

    return Chequeo(
        "Blindaje Grilla ↔ Motor",
        "ok",
        f"{len(claves)} temas validados · 0 precios públicos · cierre 100% orgánico",
    )


def diagnosticar(probar_red: bool = False) -> list[Chequeo]:
    entorno.preparar()
    chequeos: list[Chequeo] = []

    ok_py = sys.version_info >= (3, 11)
    chequeos.append(
        Chequeo(
            "Python",
            "ok" if ok_py else "falla",
            platform.python_version(),
            None if ok_py else "Se necesita Python 3.11 o superior (el instalador usa 3.12).",
        )
    )

    for nombre, paquete in (
        ("Manim", "manim"),
        ("manim-voiceover", "manim-voiceover"),
        ("edge-tts", "edge-tts"),
        ("SciPy (las simulaciones)", "scipy"),
        ("SymPy (los dibujos)", "sympy"),
    ):
        version = _version(paquete)
        chequeos.append(
            Chequeo(
                nombre,
                "ok" if version else "falla",
                version or "no instalado",
                None if version else "Ejecuta ./scripts/instalar_mac.sh",
            )
        )

    latex, dvisvgm = entorno.latex_disponible()
    if latex and dvisvgm:
        ok, detalle = _probar_latex()
        chequeos.append(
            Chequeo(
                "LaTeX (fórmulas)",
                "ok" if ok else "falla",
                detalle if ok else f"error: {detalle}",
                None if ok else "Instala los paquetes: sudo tlmgr install standalone preview dvisvgm",
            )
        )
    else:
        falta = "latex" if not latex else "dvisvgm"
        chequeos.append(
            Chequeo(
                "LaTeX (fórmulas)",
                "falla",
                f"no encuentro «{falta}»",
                "Ejecuta ./scripts/instalar_mac.sh (instala BasicTeX) y abre una terminal nueva.",
            )
        )

    ffmpeg = entorno.ffmpeg_con_libass()
    if ffmpeg:
        chequeos.append(Chequeo("FFmpeg con libass (subtítulos)", "ok", ffmpeg))
    else:
        otro = entorno.ffmpeg_cualquiera()
        chequeos.append(
            Chequeo(
                "FFmpeg con libass (subtítulos)",
                "falla",
                f"{otro} no trae libass" if otro else "no instalado",
                "brew install ffmpeg-full",
            )
        )

    from . import tipografia

    faltan = tipografia.faltantes()
    try:
        registradas = entorno.registrar_fuentes()
    except Exception:
        registradas = False
    ok_letras = not faltan and registradas
    if ok_letras:
        detalle = f"{len(tipografia.FAMILIAS)} familias ({', '.join(tipografia.FAMILIAS)})"
    else:
        detalle = f"faltan: {', '.join(faltan)}" if faltan else "no se pudieron registrar"
    chequeos.append(
        Chequeo(
            "Letras",
            "ok" if ok_letras else "falla",
            detalle,
            None if ok_letras else "Vuelve a descargar el repo (git pull).",
        )
    )
    from . import postproduccion

    ok_fuente, detalle_fuente = postproduccion.fuente_subtitulos_ok()
    chequeos.append(
        Chequeo(
            "Fuente de subtítulos (libass)",
            "ok" if ok_fuente else "falla",
            detalle_fuente,
            None if ok_fuente else "Las letras deben estar en src/tpi_videos/assets/fuentes (git pull).",
        )
    )
    chequeos.append(_chequear_estilos())
    version_panel = _version("nicegui")
    chequeos.append(
        Chequeo(
            "Panel de control",
            "ok" if version_panel else "falla",
            f"NiceGUI {version_panel} · ábrelo con ./tpi panel" if version_panel else "no instalado",
            None if version_panel else "Ejecuta ./scripts/instalar_mac.sh (instala lo nuevo)",
        )
    )
    from .icono import NOMBRE, escritorio

    icono = escritorio() / NOMBRE
    donde = "en tu Escritorio" if icono.parent.name == "Desktop" else str(icono)
    chequeos.append(
        Chequeo(
            "Ícono del panel (opcional)",
            "ok" if icono.exists() else "opcional",
            donde if icono.exists() else "no está en tu Escritorio",
            None if icono.exists() else "Créalo con: ./tpi icono (te lo muestra en Finder)",
        )
    )

    from . import whisper_sync

    motivo = whisper_sync.problema()
    chequeos.append(
        Chequeo(
            "Whisper (opcional)",
            "ok" if motivo is None else "opcional",
            _version("openai-whisper")
            if motivo is None
            else f"{motivo}: los subtítulos usan las marcas de la voz",
            None
            if motivo is None
            else 'Para gTTS o `tpi subtitular`: uv pip install --python .venv/bin/python -e ".[whisper]"',
        )
    )

    from . import ia

    clave = ia.obtener_clave()
    if clave and probar_red:
        try:
            ia.probar_clave(clave)
            chequeos.append(
                Chequeo("IA para redactar (opcional)", "ok", f"clave válida · {ia.MODELO_POR_DEFECTO}")
            )
        except Exception as e:  # ErrorMotor con el motivo
            chequeos.append(Chequeo("IA para redactar (opcional)", "falla", getattr(e, "mensaje", str(e)),
                                    getattr(e, "ayuda", None)))  # fmt: skip
    else:
        chequeos.append(
            Chequeo(
                "IA para redactar (opcional)",
                "ok" if clave else "opcional",
                "clave de Gemini configurada" if clave else "sin clave: ./tpi redactar no funcionará",
                None if clave else ia.AYUDA_CLAVE,
            )
        )

    from .config import cargar_marca

    voz = cargar_marca().voz
    if voz.proveedor == "gemini":
        # Con la voz de Gemini, la clave deja de ser opcional: sin ella no hay video con voz.
        chequeos.append(
            Chequeo(
                "Voz de Gemini",
                "ok" if clave else "falla",
                f"{voz.nombre} · se oye en el primer video" if clave else "sin clave de Gemini",
                None if clave else "Guarda tu clave con ./tpi clave, o vuelve a la voz gratis: --voz edge",
            )
        )

    chequeo_grilla = _chequear_grilla_web()
    if chequeo_grilla is not None:
        chequeos.append(chequeo_grilla)

    if probar_red:
        ok, detalle = _probar_voz()
        chequeos.append(
            Chequeo(
                "Voz neural (internet)",
                "ok" if ok else "falla",
                detalle,
                None if ok else "Revisa tu conexión. Sin internet usa --voz silencio.",
            )
        )
    return chequeos
