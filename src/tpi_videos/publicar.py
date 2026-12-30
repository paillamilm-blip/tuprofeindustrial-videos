"""Kit de publicación de un video: portada (PNG) y textos para YouTube Shorts, TikTok y Reels.

- La portada es el cuadro del gancho sin subtítulos (la pregunta grande, el emoji y la fórmula).
- Los textos los escribe Gemini a partir del guion. Sin clave (o con ``--sin-ia``) se arman con una
  plantilla a partir del mismo guion, así el kit siempre se puede crear.
- Todo queda junto al video: ``portada.png``, ``publicacion.md`` (para leer y copiar) y ``publicacion.json``.
"""

from __future__ import annotations

import json
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field

from .entorno import PLANTILLAS_DIR, escribir_atomico, raiz_proyecto
from .errores import ErrorMotor
from .guion import HASHTAGS_GENERICOS, Guion, cargar_guion, sin_tildes

HASHTAGS_MATERIA = {
    "matematica": ["#matematicas", "#algebra"],
    "fisica": ["#fisica", "#ciencia"],
    "ingenieria": ["#ingenieria", "#electricidad"],
}
HASHTAGS_BASE = [
    "#tuprofeindustrial",
    "#ejerciciosresueltos",
    "#estudiantes",
    "#profe",
    "#aprendeentiktok",
    "#chile",
]

# La plataforma ya tiene su propio botón para declarar contenido con IA: el motor no repite una
# frase automática en la descripción ni en el caption. Solo una clonación de voz o un deepfake
# llevan su etiqueta propia, porque la validación del guion la exige.
LARGO_TIKTOK = 2200  # TikTok permite hasta 2.200 caracteres (antes 150)
# Lo que el texto de TikTok puede ocupar. Se deja el nombre por compatibilidad: ya no hay aviso fijo.
LARGO_TIKTOK_SIN_AVISO = LARGO_TIKTOK
_CAMPOS_CON_AVISO = ("descripcion_youtube", "texto_tiktok", "texto_instagram")


def _con_aviso(texto: str, aviso: str | None) -> str:
    """Agrega una etiqueta propia (clonación/deepfake) si el guion la exige; nunca una genérica."""
    if not aviso or aviso.lower() in texto.lower():
        return texto
    return f"{texto.rstrip()}\n\n{aviso}"


class TextosPublicacion(BaseModel):
    titulo_youtube: str = Field(description="Título para YouTube Shorts, máximo 70 caracteres")
    descripcion_youtube: str = Field(description="2 o 3 frases y una invitación a suscribirse, sin hashtags")
    texto_tiktok: str = Field(description="Texto para TikTok, máximo 150 caracteres, invita a comentar")
    texto_instagram: str = Field(description="Texto para Reels: 2 a 4 frases cortas y una pregunta al final")
    hashtags: list[str] = Field(description="De 8 a 12 hashtags en español, cada uno empieza con #")


class TextosConRedes(TextosPublicacion):
    """Los mismos textos, más las etiquetas propias de cada red cuando el guion las declara."""

    hashtags_instagram: list[str] | None = None
    hashtags_tiktok: list[str] | None = None
    hashtags_youtube: list[str] | None = None


@dataclass
class Kit:
    carpeta: Path
    portada: Path
    textos: TextosPublicacion
    con_ia: bool
    archivo: Path  # publicacion.md
    aviso: str | None = None  # ej. por qué no se usó la IA
    historias: dict[str, Path] = field(default_factory=dict)
    carrusel: list[Path] = field(default_factory=list)
    hoja_carrusel: Path | None = None
    formulario_pdf: Path | None = None


def _carpeta_del_video(entrada: Path) -> Path:
    """Acepta el video, su carpeta o el guion (busca salida/<nombre-del-guion>/)."""
    from .render import slug

    entrada = entrada.expanduser()
    if entrada.is_dir():
        carpeta = entrada
    elif entrada.suffix.lower() in (".yaml", ".yml"):
        carpeta = raiz_proyecto() / "salida" / slug(entrada.stem)
    else:
        carpeta = entrada.parent
    if not (carpeta / "linea_de_tiempo.json").exists():
        raise ErrorMotor(
            f"No encuentro un video creado en «{carpeta}».",
            ayuda="Primero crea el video: ./tpi crear guiones/mi_guion.yaml",
        )
    return carpeta


def guion_del_video(carpeta: Path, linea: dict[str, Any]) -> Path | None:
    """El guion del que salió el video. Los videos de versiones anteriores no lo anotaban: se busca en
    guiones/ el que tiene el mismo nombre que la carpeta del video."""
    from .render import slug

    ruta = Path(linea.get("guion") or "")
    if ruta.is_file():
        return ruta
    for candidato in sorted((raiz_proyecto() / "guiones").rglob("*.yaml")):
        if slug(candidato.stem) == carpeta.name:
            return candidato
    return None


def _video_sin_subtitulos(carpeta: Path, linea: dict[str, Any]) -> Path:
    """El video de Manim antes de quemar subtítulos (el de mejor calidad que haya)."""
    intermedio = Path(linea.get("intermedio") or "")
    candidatos = [intermedio] if intermedio.is_file() else []
    candidatos += sorted(
        carpeta.glob("manim/videos/*/animacion.mp4"), key=lambda p: p.stat().st_size, reverse=True
    )
    candidatos += sorted(p for p in carpeta.glob("*.mp4"))
    for c in candidatos:
        if c.is_file():
            return c
    raise ErrorMotor(f"No encuentro el video en {carpeta}.", ayuda="Vuelve a crearlo con ./tpi crear …")


def crear_portada(carpeta: Path, linea: dict[str, Any], guion: Guion | None = None) -> Path:
    if guion is not None:
        try:
            from .portada import crear_portada as crear_portada_grafica

            return crear_portada_grafica(carpeta, linea, guion)
        except Exception:
            pass

    from .postproduccion import extraer_cuadro

    gancho = next((b for b in linea["bloques"] if b["seccion"] == "gancho"), linea["bloques"][0])
    momento = gancho["inicio"] + max(0.1, gancho["duracion"] - 0.15)
    return extraer_cuadro(_video_sin_subtitulos(carpeta, linea), momento, carpeta / "portada.png")


def es_ejercicio(guion: Guion) -> bool:
    """¿El video resuelve un ejercicio? Sin ``contenido`` (guiones de antes), sí: su copy no cambia."""
    return guion.contenido is None or "ejercicio" in guion.contenido.intenciones


def textos_de_plantilla(guion: Guion) -> TextosPublicacion:
    reto = f"\n\n✍️ Ahora tú: {guion.reto.texto}" if guion.reto else ""
    if not es_ejercicio(guion):
        # Un dato, mito o error: el copy sale de lo que enseña, sin «lo resolvemos» ni «ejercicios».
        objetivo = guion.contenido.objetivo
        etiquetas = [*HASHTAGS_MATERIA.get(guion.materia, []), *HASHTAGS_BASE]
        return TextosPublicacion(
            titulo_youtube=guion.titulo[:70],
            descripcion_youtube=f"{guion.gancho.texto}\n{objetivo}\n\n{SUSCRIBETE_CONTENIDO}",
            texto_tiktok=f"{guion.gancho.texto} {LLAMADOS_DE_SIEMPRE[0]}"[:150],
            texto_instagram=f"{guion.gancho.texto}\n\n{guion.enunciado.texto}\n{objetivo}{reto}"
            f"\n\n{LLAMADOS_DE_SIEMPRE[0]}",
            hashtags=[h for h in etiquetas if h not in _DE_EJERCICIO],
        )
    return TextosPublicacion(
        titulo_youtube=guion.titulo[:70],
        descripcion_youtube=f"{guion.gancho.texto}\n{guion.enunciado.texto}. Lo resolvemos paso a paso."
        f"\n\n{SUSCRIBETE}",
        texto_tiktok=f"{guion.gancho.texto} {LLAMADOS_DE_SIEMPRE[0]}"[:150],
        texto_instagram=f"{guion.gancho.texto}\n\n{guion.enunciado.texto}{reto}\n\n{LLAMADOS_DE_SIEMPRE[1]}",
        hashtags=[*HASHTAGS_MATERIA.get(guion.materia, []), *HASHTAGS_BASE],
    )


def textos_de_metadatos(guion: Guion) -> TextosPublicacion | None:
    """Los textos que ya trae el guion (bloque ``metadatos``): no hace falta volver a pedirlos."""
    m = guion.metadatos
    if m is None:
        return None
    reto = f"\n\n✍️ Ahora tú: {guion.reto.texto}" if guion.reto else ""
    primera = m.descripcion.split("\n")[0].strip()
    return TextosPublicacion(
        titulo_youtube=m.titulo,
        descripcion_youtube=f"{m.descripcion}\n\n{SUSCRIBETE}",
        texto_tiktok=(primera if len(primera) <= 150 else m.titulo)[:150],
        texto_instagram=f"{m.descripcion}{reto}\n\n{LLAMADOS_DE_SIEMPRE[1]}",
        hashtags=list(m.hashtags),
    )


LLAMADOS_DE_SIEMPRE = ("Te leo en los comentarios 👇", "¿Lo resolviste igual? 👇")
SUSCRIBETE = "Suscríbete para más ejercicios resueltos."
SUSCRIBETE_CONTENIDO = "Suscríbete para entender más matemática, física e ingeniería."
_DE_EJERCICIO = {"#ejerciciosresueltos"}


def segun_contenido(textos: TextosPublicacion, guion: Guion) -> TextosPublicacion:
    """Un dato, mito o error no se anuncia como ejercicio resuelto (vale también para la IA)."""
    if es_ejercicio(guion):
        return textos

    def limpio(texto: str) -> str:
        return texto.replace(LLAMADOS_DE_SIEMPRE[1], LLAMADOS_DE_SIEMPRE[0]).replace(
            SUSCRIBETE, SUSCRIBETE_CONTENIDO
        )

    return textos.model_copy(
        update={
            "descripcion_youtube": limpio(textos.descripcion_youtube),
            "texto_tiktok": limpio(textos.texto_tiktok),
            "texto_instagram": limpio(textos.texto_instagram),
            "hashtags": [h for h in textos.hashtags if h.lower() not in _DE_EJERCICIO],
        }
    )


def _sin_llamado_de_siempre(texto: str) -> str:
    for viejo in LLAMADOS_DE_SIEMPRE:
        texto = texto.replace(viejo, "")
    return texto.rstrip()


def _texto_con_llamado(texto: str, llamado: str, separador: str) -> str:
    if llamado.casefold() in texto.casefold():
        return texto
    base = _sin_llamado_de_siempre(texto)
    return f"{base}{separador}{llamado}" if base else llamado


def _tiktok_con_llamado(texto: str, llamado: str | None) -> str:
    llamado = (llamado or "").strip()
    if not llamado:
        return texto
    tiktok = _texto_con_llamado(texto, llamado, " ")
    if len(tiktok) > LARGO_TIKTOK_SIN_AVISO:
        espacio = LARGO_TIKTOK_SIN_AVISO - len(llamado) - 2
        # Sin el llamado que ya traía (de la IA) ni el de siempre: si no, salía dos veces.
        base = _sin_llamado_de_siempre(texto)
        donde = base.casefold().find(llamado.casefold())
        if donde >= 0:
            base = (base[:donde] + base[donde + len(llamado) :]).strip()
        tiktok = f"{base[:espacio].rstrip()}… {llamado}" if espacio > 10 and base else llamado
        tiktok = tiktok[:LARGO_TIKTOK_SIN_AVISO]
    return tiktok


def _youtube_con_llamado(texto: str, llamado: str | None) -> str:
    llamado = (llamado or "").strip()
    if not llamado or llamado.casefold() in texto.casefold():
        return texto
    cierre = next((x for x in (SUSCRIBETE, SUSCRIBETE_CONTENIDO) if x in texto), None)
    if cierre:
        return texto.replace(cierre, f"{llamado}\n\n{cierre}")
    return f"{texto.rstrip()}\n\n{llamado}"


def aplicar_llamado(textos: TextosPublicacion, llamado: str | None) -> TextosPublicacion:
    """El llamado a la acción que eligió el profe reemplaza al de siempre en los tres textos.

    Vale para la plantilla, los metadatos del guion y lo que escribió la IA: si la IA ya lo puso, no
    se repite. En TikTok se acorta el resto (nunca el llamado) para no pasar de 150 caracteres.
    """
    llamado = (llamado or "").strip()
    if not llamado:
        return textos
    return textos.model_copy(
        update={
            "texto_tiktok": _tiktok_con_llamado(textos.texto_tiktok, llamado),
            "texto_instagram": _texto_con_llamado(textos.texto_instagram, llamado, "\n\n"),
            "descripcion_youtube": _youtube_con_llamado(textos.descripcion_youtube, llamado),
        }
    )


def requiere_etiqueta_ia(guion: Guion) -> bool:
    """True cuando el video usa B-roll sintético o avatar animado y exige divulgación en redes."""
    usa_broll_sintetico = bool(getattr(guion, "broll", None) and getattr(guion.broll, "sintetico", False))
    usa_avatar = getattr(guion, "avatar", None) is not None
    return usa_broll_sintetico or usa_avatar


def aviso_de_ia(guion: Guion) -> str | None:
    """La etiqueta propia que exige el guion, o nada.

    La voz estándar de catálogo (Gemini Charon) no pide consentimiento ni etiqueta: la plataforma
    ya tiene su botón para declarar contenido con IA. Solo la clonación de una voz real y el
    deepfake llevan aquí su etiqueta visible.
    """
    ia = guion.confianza.ia if guion.confianza else None
    if ia and ia.sintetica and ia.tipo in ("clonacion", "deepfake") and ia.etiqueta:
        return ia.etiqueta
    return None


def aplicar_redes(textos: TextosPublicacion, guion: Guion) -> TextosConRedes:
    """Usa el perfil de cada red; lo que no declare cae al llamado y a los hashtags globales."""
    perfiles = guion.redes
    if perfiles is None:
        return TextosConRedes.model_validate(aplicar_llamado(textos, guion.llamado).model_dump())

    def perfil(red: str):
        return getattr(perfiles, red, None)

    def texto_de(red: str, campo: str) -> str:
        propio = perfil(red)
        return propio.caption if propio and propio.caption else getattr(textos, campo)

    def llamado_de(red: str) -> str | None:
        propio = perfil(red)
        return (propio.llamado if propio and propio.llamado else guion.llamado) or None

    def etiquetas_de(red: str) -> list[str] | None:
        propio = perfil(red)
        return propio.hashtags if propio is not None and propio.hashtags is not None else None

    return TextosConRedes.model_validate(
        textos.model_dump()
        | {
            "descripcion_youtube": _youtube_con_llamado(
                texto_de("youtube", "descripcion_youtube"), llamado_de("youtube")
            ),
            "texto_tiktok": _tiktok_con_llamado(texto_de("tiktok", "texto_tiktok"), llamado_de("tiktok")),
            "texto_instagram": _texto_con_llamado(
                texto_de("instagram", "texto_instagram"), llamado_de("instagram") or "", "\n\n"
            )
            if llamado_de("instagram")
            else texto_de("instagram", "texto_instagram"),
            "hashtags_instagram": etiquetas_de("instagram"),
            "hashtags_tiktok": etiquetas_de("tiktok"),
            "hashtags_youtube": etiquetas_de("youtube"),
        }
    )


def textos_con_ia(guion: Guion, modelo: str | None = None) -> TextosPublicacion:
    from . import ia
    from .redactor import pedir_json

    sistema = (PLANTILLAS_DIR / "ia" / "publicar.md").read_text(encoding="utf-8")
    datos = guion.model_dump(
        exclude_none=True, exclude={"voz", "velocidad", "tema", "confianza", "redes"}
    )
    contenido = [f"GUION DEL VIDEO (JSON):\n{json.dumps(datos, ensure_ascii=False)}"]
    modelo = modelo or ia.MODELO_POR_DEFECTO
    return pedir_json(ia.cliente(), modelo, sistema, contenido, TextosPublicacion, "low")


def _etiquetas_limpias(valor: list[str]) -> list[str]:
    etiquetas: list[str] = []
    for h in valor:
        # La IA puede devolver varias etiquetas pegadas en un elemento («#fisica刻#paes»):
        # se parte por # y cada pedazo queda sólo con letras, números y guion bajo.
        for pedazo in h.split("#"):
            etiqueta = "#" + "".join(
                ch for ch in sin_tildes(pedazo).lower() if ch in "abcdefghijklmnopqrstuvwxyz0123456789_ñ"
            )
            if len(etiqueta) > 1 and etiqueta.lower() not in (e.lower() for e in etiquetas):
                etiquetas.append(etiqueta)
    return etiquetas


def _limpiar(textos: TextosPublicacion, aviso: str | None = None) -> TextosPublicacion:
    etiquetas = _etiquetas_limpias(textos.hashtags)
    if "#tuprofeindustrial" not in (e.lower() for e in etiquetas):
        etiquetas.insert(0, "#tuprofeindustrial")
    # Ya no se agrega «Creado con IA.»: la plataforma tiene su propio botón. Solo una etiqueta
    # propia de clonación/deepfake se conserva y se reserva su espacio en TikTok.
    limite_tiktok = LARGO_TIKTOK - (len(aviso) + 2 if aviso else 0)
    tiktok = textos.texto_tiktok
    if len(tiktok) > limite_tiktok:
        textos = textos.model_copy(update={"texto_tiktok": tiktok[: limite_tiktok - 1].rstrip() + "…"})
    textos = textos.model_copy(update={c: _con_aviso(getattr(textos, c), aviso) for c in _CAMPOS_CON_AVISO})
    cambios: dict[str, Any] = {"hashtags": etiquetas[:12], "titulo_youtube": textos.titulo_youtube[:100]}
    for campo, tope in (
        ("hashtags_instagram", 5),
        ("hashtags_tiktok", 5),
        ("hashtags_youtube", 8),
    ):
        propio = getattr(textos, campo, None)
        if propio is not None:
            cambios[campo] = [
                h for h in _etiquetas_limpias(propio) if h.lstrip("#").lower() not in HASHTAGS_GENERICOS
            ][:tope]
    return textos.model_copy(update=cambios)


def _markdown(textos: TextosPublicacion, guion: Guion) -> str:
    # Estrategia 2026: IG máximo 5 hashtags; TikTok 1 a 5 temáticos sin etiquetas genéricas.
    etiquetas_limpias = [h for h in textos.hashtags if h.lstrip("#").lower() not in HASHTAGS_GENERICOS]
    propias_ig = getattr(textos, "hashtags_instagram", None)
    propias_tiktok = getattr(textos, "hashtags_tiktok", None)
    propias_yt = getattr(textos, "hashtags_youtube", None)
    etiquetas_ig = " ".join(propias_ig if propias_ig is not None else etiquetas_limpias[:5])
    etiquetas_tiktok = " ".join(propias_tiktok if propias_tiktok is not None else etiquetas_limpias[:5])
    etiquetas_yt = " ".join(propias_yt if propias_yt is not None else etiquetas_limpias[:8])
    hora_sugerida = getattr(guion, "publicar_a_las", None)
    # La hora la declaró el pilar (ámbar es de noche) y quedó escrita en el guion: se anota, no se programa.
    hora = (
        [
            "",
            f"> 🕘 **Hora sugerida:** publicar a las {hora_sugerida}. Es un dato editorial del"
            " pilar, no es una automatización.",
        ]
        if hora_sugerida
        else []
    )
    titulos_ab = [t.strip() for t in (getattr(guion, "titulos_ab", None) or []) if t.strip()][:3]
    video_rel = (getattr(guion, "video_relacionado", None) or "").strip()
    extras_yt: list[str] = []
    if titulos_ab:
        extras_yt.append("**Títulos A/B (`Test & Compare`):** " + " | ".join(titulos_ab))
    if video_rel:
        extras_yt.append(f"**Video relacionado (puente largo):** {video_rel}")
    auditoria_lineas: list[str] = []
    if getattr(guion, "fuente", None):
        auditoria_lineas.append(f"📚 Fuente: {guion.fuente.strip()}")
    if getattr(guion, "linea_base", None):
        auditoria_lineas.append(f"📐 Línea base: {guion.linea_base.strip()}")
    bloque_aud = ("\n" + "\n".join(auditoria_lineas)) if auditoria_lineas else ""
    aviso_sintetico = (
        "> 🤖 **Divulgación YouTube 2026:** marca «Contenido alterado o sintético» si el video usa voz sintética o IA."
        if aviso_de_ia(guion)
        else ""
    )
    return "\n".join(
        [
            f"# Kit de publicación · {guion.titulo}",
            *hora,
            "",
            "## YouTube Shorts",
            f"**Título:** {textos.titulo_youtube}",
            *extras_yt,
            "",
            f"{textos.descripcion_youtube}{bloque_aud}",
            "",
            etiquetas_yt,
            *(["" , aviso_sintetico] if aviso_sintetico else []),
            "",
            "## TikTok",
            f"{textos.texto_tiktok}{bloque_aud} {etiquetas_tiktok}".strip(),
            "",
            "> 💡 **Tip TikTok 2026:** Marca siempre «Contenido generado por IA». Responde preguntas en comentarios durante la primera hora.",
            "",
            "## Instagram Reels",
            f"{textos.texto_instagram}{bloque_aud}",
            "",
            etiquetas_ig,
            "",
            "> 🔍 **SEO Instagram & Google:** Primeros 125 caracteres optimizados para búsqueda. CTA enfocado en envíos por DM.",
            "",
            "## Historias (Instagram & TikTok Stories)",
            "",
            "### 1. Historia Encuesta / Quiz interactivo",
            "- Imagen: `historia_01_encuesta.png`",
            "- Acción: Sube la imagen a Stories y coloca el sticker de Encuesta con las opciones A y B.",
            "",
            "### 2. Historia Compartir el Reel",
            "- Acción: Comparte el Reel recién publicado a tus historias con el texto:",
            '  "Mira la explicación en el reel."',
            "",
            "### 3. Historia Tutorías Personalizadas",
            "- Imagen: `historia_02_clases.png`",
            "- Beneficios: Online para todo Chile · Presencial en Santiago.",
            "- Acción: Sube la imagen y agrega el sticker de respuesta / DM:",
            '  "Responde «TUTORÍA» a esta historia y te envío horarios y cupos disponibles 📩"',
            "",
        ]
    )


def exportar_copy_txt(guion: Guion, destino: Path) -> Path:
    """Exporta automáticamente un archivo ``.txt`` junto al video con copy para YT, IG, FB y TikTok."""
    base = textos_de_metadatos(guion) or textos_de_plantilla(guion)
    textos = _limpiar(aplicar_redes(segun_contenido(base, guion), guion), aviso=aviso_de_ia(guion))
    etiquetas_limpias = [h for h in textos.hashtags if h.lstrip("#").lower() not in HASHTAGS_GENERICOS]
    tags_ig = " ".join(getattr(textos, "hashtags_instagram", None) or etiquetas_limpias[:5])
    tags_tt = " ".join(getattr(textos, "hashtags_tiktok", None) or etiquetas_limpias[:5])
    tags_yt = " ".join(getattr(textos, "hashtags_youtube", None) or etiquetas_limpias[:8])

    auditoria: list[str] = []
    if (guion.fuente or "").strip():
        auditoria.append(f"Fuente: {guion.fuente.strip()}")
    if (guion.linea_base or "").strip():
        auditoria.append(f"Línea base: {guion.linea_base.strip()}")
    bloque_aud = ("\n" + "\n".join(auditoria)) if auditoria else ""

    lineas = [
        f"TÍTULO CORTO: {textos.titulo_youtube}",
        "",
        "=== YOUTUBE SHORTS ===",
        f"Título: {textos.titulo_youtube}",
        f"{textos.descripcion_youtube}{bloque_aud}",
        tags_yt,
        "",
        "=== INSTAGRAM REELS ===",
        f"{textos.texto_instagram}{bloque_aud}",
        tags_ig,
        "",
        "=== FACEBOOK REELS ===",
        f"{textos.titulo_youtube}",
        f"{textos.texto_instagram}{bloque_aud}",
        tags_ig,
        "",
        "=== TIKTOK ===",
        f"{textos.texto_tiktok}{bloque_aud}",
        tags_tt,
        "",
    ]
    destino.parent.mkdir(parents=True, exist_ok=True)
    escribir_atomico(destino, "\n".join(lineas))
    return destino


def crear_kit(
    entrada: Path,
    con_ia: bool = True,
    modelo: str | None = None,
    avisar: Callable[[str], None] = lambda m: None,
    con_carrusel: bool = False,
) -> Kit:
    from . import ia

    carpeta = _carpeta_del_video(entrada)
    linea = json.loads((carpeta / "linea_de_tiempo.json").read_text(encoding="utf-8"))
    ruta_guion = guion_del_video(carpeta, linea)
    if ruta_guion is None:
        raise ErrorMotor(
            f"No encuentro el guion de este video en guiones/ (busqué uno llamado «{carpeta.name}»).",
            ayuda="Si lo renombraste o borraste, vuelve a crear el video con ./tpi crear guiones/… y repite.",
        )
    guion = cargar_guion(ruta_guion)
    avisar("Creando la portada…")
    portada = crear_portada(carpeta, linea, guion)

    avisos: list[str] = []
    if linea.get("calidad") == "borrador":
        avisos.append(
            "La portada salió del borrador (más pequeña): crea el video final y vuelve a crear el kit."
        )
    usar_ia = con_ia and ia.obtener_clave() is not None
    if con_ia and not usar_ia and guion.metadatos is None:
        avisos.append(
            "Sin clave de Gemini: los textos se armaron con una plantilla (./tpi clave para usar IA)."
        )
    textos = textos_de_metadatos(guion)
    if textos is not None:
        avisar("El guion ya trae título, descripción y hashtags: uso esos.")
    elif usar_ia:
        avisar("Gemini está escribiendo el título, la descripción y los hashtags…")
        try:
            textos = textos_con_ia(guion, modelo)
        except ErrorMotor as e:  # el kit igual se crea, con la plantilla
            avisos.append(f"No se pudo usar la IA ({e.mensaje}); los textos se armaron con una plantilla.")
        except Exception as e:  # una caída rara de la IA no debe botar un video ya hecho
            avisos.append(f"No se pudo usar la IA ({e}); los textos se armaron con una plantilla.")
    aviso = " ".join(avisos) or None
    con_ia_real = textos is not None and guion.metadatos is None
    textos = textos or textos_de_plantilla(guion)
    textos = aplicar_redes(segun_contenido(textos, guion), guion)
    textos = _limpiar(textos, aviso=aviso_de_ia(guion))

    avisar("Generando historias para Instagram y TikTok…")
    rutas_historias: dict[str, str] = {}
    obj_historias = {}
    try:
        from .historias import crear_historias

        obj_historias = crear_historias(carpeta, guion)
        rutas_historias = {k: str(v) for k, v in obj_historias.items()}
    except Exception as e:
        avisos.append(f"No se pudieron generar las historias: {e}")

    rutas_carrusel: list[Path] = []
    hoja_carrusel: Path | None = None
    formulario_pdf: Path | None = None
    if con_carrusel:
        avisar("Generando carrusel de 9 láminas y formulario de bolsillo…")
        try:
            from .carrusel import crear_carrusel, crear_formulario_pdf, crear_hoja_completa

            rutas_carrusel = crear_carrusel(carpeta, guion)
            hoja_carrusel = crear_hoja_completa(
                carpeta / "carrusel", carpeta / "carrusel_hoja_completa.jpg"
            )
            formulario_pdf = crear_formulario_pdf(carpeta, guion)
        except Exception as e:
            avisos.append(f"No se pudo generar el carrusel: {e}")

    archivo = carpeta / "publicacion.md"
    escribir_atomico(archivo, _markdown(textos, guion))
    from .asesor_gancho import adn_gancho

    datos = {
        "portada": str(portada),
        "historias": rutas_historias,
        "carrusel": [str(p) for p in rutas_carrusel],
        "hoja_carrusel": str(hoja_carrusel) if hoja_carrusel else None,
        "formulario_pdf": str(formulario_pdf) if formulario_pdf else None,
        "con_ia": con_ia_real,
        "requiere_etiqueta_ia": requiere_etiqueta_ia(guion),
        "adn_gancho": adn_gancho(guion),
        **textos.model_dump(),
    }
    escribir_atomico(carpeta / "publicacion.json", json.dumps(datos, ensure_ascii=False, indent=2))
    return Kit(
        carpeta=carpeta,
        portada=portada,
        textos=textos,
        con_ia=con_ia_real,
        archivo=archivo,
        aviso=aviso,
        historias=obj_historias,
        carrusel=rutas_carrusel,
        hoja_carrusel=hoja_carrusel,
        formulario_pdf=formulario_pdf,
    )
