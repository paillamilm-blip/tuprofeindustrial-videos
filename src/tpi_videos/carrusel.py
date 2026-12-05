"""Generador de Carruseles Educativos (4:5, 1080×1350) y Formularios de Bolsillo (PDF).

Diseñado para Instagram (formato 4:5 deslizable) y TikTok (Modo Foto):
1. Estilo Minimalista de Ingeniería Real (inspiración Apple / 3Blue1Brown).
2. Conexión de marca con toques sutiles del logo oficial:
   - Teal Petróleo Industrial: #087675 (rgb: 8, 118, 117)
   - Carbón Petróleo Profundo: #172228 (rgb: 23, 34, 40)
   - Blanco Técnico Satinado: #FCFDFE (rgb: 252, 253, 254)
3. Arquitectura Modular de 9 Láminas (Calibración Algorítmica 2026):
   - Slide 1: Portada / Hook visual con zona segura 3:4.
   - Slide 2: El Segundo Gancho autónomo (Mecánica Re-serve del Feed).
   - Slide 3: Pregunta Oficial del DEMRE y datos clave.
   - Slide 4: Paso 1 (El primer movimiento analítico).
   - Slide 5: Pasos 2 y 3 (Desenlace formal y solución verificada).
   - Slide 6: Estrategia de Descarte en 15s (Alternativas trampa DEMRE).
   - Slide 7: Formulario de Bolsillo / Chuleta (Imán de Guardados).
   - Slide 8: Acertijo / reto comunitario (+36% comentarios).
   - Slide 9: CTA por DM con palabra clave (+202% comentarios), sin precios en pantalla.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Callable
from PIL import Image, ImageDraw, ImageFont

from .entorno import raiz_proyecto
from .guion import Guion

ANCHO = 1080
ALTO = 1350  # 4:5 Instagram Feed

# Paleta de Marca Oficial @tuprofeindustrial
COLOR_TEAL = (8, 118, 117, 255)         # #087675 (Teal Petróleo Oficial)
COLOR_TEAL_LIGHT = (10, 150, 149, 255)   # #0A9695 (Teal brillante para acentos)
COLOR_TEAL_TINT = (232, 244, 244, 255)   # Tinte pastel suave y luminoso
COLOR_DARK = (23, 34, 40, 255)          # #172228 (Carbón Petróleo Profundo de contornos)
COLOR_MUTED = (100, 116, 139, 255)      # #64748B (Gris Slate Técnico)
COLOR_MUTED_LIGHT = (148, 163, 184, 255)# #94A3B8 (Ejes y cotas)
COLOR_LINE = (230, 235, 238, 255)       # #E6EBEE (Separador arquitectónico)
COLOR_BG = (252, 253, 254, 255)         # #FCFDFE (Blanco técnico satinado)
COLOR_ERROR = (220, 38, 38, 255)        # #DC2626 (Rojo advertencia cazabobos)
COLOR_ERROR_TINT = (254, 242, 242, 255)  # Fondo suave error


def _limpiar_tex(tex: str) -> str:
    """Convierte notación LaTeX a glifos matemáticos limpios y legibles (cero LaTeX crudo)."""
    import re

    if not tex:
        return ""
    t = tex
    # Reemplazar \text{...} y \operatorname{...} conservando su contenido
    t = re.sub(r"\\text\{([^}]*)\}", r"\1", t)
    t = re.sub(r"\\operatorname\{([^}]*)\}", r"\1", t)
    t = re.sub(r"\\mathbb\{R\}", "R", t)
    # Raíces y fracciones anidadas simples antes de quitar llaves
    for _ in range(3):
        t = re.sub(r"\\sqrt\{([^{}]+)\}", lambda m: f"√({m.group(1)})" if len(m.group(1)) > 2 else f"√{m.group(1)}", t)
        def _fmt_frac(m: re.Match[str]) -> str:
            num, den = m.group(1).strip(), m.group(2).strip()
            env_num = (" " in num or "+" in num or "-" in num) and not num.startswith(("√(", "("))
            env_den = (" " in den or "+" in den or "-" in den) and not den.startswith(("√(", "("))
            n_s = f"({num})" if env_num else num
            d_s = f"({den})" if env_den else den
            return f"{n_s} / {d_s}"

        t = re.sub(r"\\frac\{([^{}]+)\}\{([^{}]+)\}", _fmt_frac, t)
    reemplazos = (
        (r"\quad", "  "),
        (r"\qquad", "   "),
        (r"\,", " "),
        (r"\;", " "),
        (r"\implies", " → "),
        (r"\Rightarrow", " → "),
        (r"\iff", " ↔ "),
        (r"\to", " → "),
        (r"\rightarrow", " → "),
        (r"\geq", "≥"),
        (r"\ge", "≥"),
        (r"\leq", "≤"),
        (r"\le", "≤"),
        (r"\neq", "≠"),
        (r"\ne", "≠"),
        (r"\approx", "≈"),
        (r"\notin", " no en "),
        (r"\in", " en "),
        (r"\cup", " U "),
        (r"\cap", " y "),
        (r"\setminus", "−"),
        (r"\sqrt", "√"),
        (r"\pm", "±"),
        (r"\pi", "π"),
        (r"\infty", "∞"),
        (r"\cdot", "·"),
        (r"\times", "×"),
        (r"\Delta", "Δ"),
        (r"\theta", "theta"),
        (r"\omega", "omega"),
        (r"\stackrel{?}{=}", " ?= "),
        (r"\square", "□"),  # el hueco por llenar de un atajo: en la lámina decía la palabra «square»
        (r"\{", "{"),
        (r"\}", "}"),
    )
    for origen, destino in sorted(reemplazos, key=lambda par: -len(par[0])):
        t = t.replace(origen, destino)
    # Limpiar llaves LaTeX residuales que no sean conjuntos explícitos como {5}
    t = re.sub(r"([_^])\{([^{}]+)\}", r"\1\2", t)
    t = t.replace("\\", "")
    t = re.sub(r"\s{2,}", " ", t)
    return t.strip()


def _linea_aviso(nota: str) -> str:
    """La viñeta del aviso, o nada: sin aviso la tarjeta no lleva línea.

    Con el aviso vacío ``f"• {nota}"`` seguía devolviendo un punto suelto, y en la lámina de guardar
    quedaba un viñeta sin texto debajo de cada fórmula.
    """
    return f"• {nota}" if nota else ""


def _ajustar(dibujo: ImageDraw.ImageDraw, texto: str, fuente: ImageFont.FreeTypeFont, ancho: int) -> list[str]:
    """Parte un texto por espacios hasta que entre en el ancho del recuadro.

    Se mide con la tipografía real (``textlength``), no contando caracteres: la fórmula larga de una
    tarjeta se partía al medio («Escalamiento de Me») y el lector se quedaba con la mitad del dato.
    """
    if not texto:
        return []
    lineas: list[str] = []
    actual = ""
    for palabra in texto.split():
        prueba = f"{actual} {palabra}".strip()
        if not actual or dibujo.textlength(prueba, font=fuente) <= ancho:
            actual = prueba
            continue
        lineas.append(actual)
        actual = palabra
    if actual:
        lineas.append(actual)
    return lineas


# El formulario de siempre: el respaldo de los guiones que no traen fórmulas propias (lámina 7).
FORMULARIO_FIJO = (
    ("Vértice de la Parábola", "V = ( -b / 2a , f(-b / 2a) )", "Eje de simetría en x = -b/2a"),
    ("Discriminante Cuadrático", "Δ = b² - 4ac", "Δ > 0: 2 cortes | Δ = 0: 1 corte | Δ < 0: 0"),
    ("Propiedades de Viète", "x₁ + x₂ = -b/a   ·   x₁ · x₂ = c/a", "Ahorra 3 minutos en despejes de k"),
    ("Escalamiento de Medidas", "Lados × k  |  Área × k²  |  Vol × k³", "En 3D el volumen siempre escala al cubo"),
)


def formulario_de_guion(guion: Guion, maximo: int = 4) -> list[tuple[str, str, str]]:
    """Las tarjetas (título, fórmula, aviso) de la lámina 7, leídas del guion que se publica.

    Sin esto la lámina salía fija con la unidad de la parábola: un carrusel de porcentajes terminaba su
    chuleta con «Vértice de la Parábola». El título es la nota del paso y la fórmula su ``tex`` limpio.
    El aviso queda para lo que el video dice *de* la fórmula —el error típico—: ``destacar`` es un término
    de la misma fórmula (para el video), y prestado a la lámina salía LaTeX crudo duplicando la tarjeta.
    """
    tarjetas: list[tuple[str, str, str]] = []
    for paso in guion.pasos:
        if not paso.tex:
            continue
        titulo = (paso.nota or "").strip() or f"Paso {len(tarjetas) + 1}"
        aviso = "Error típico" if paso.error else ""
        tarjetas.append((titulo, _limpiar_tex(paso.tex), aviso))
        if len(tarjetas) >= maximo:
            break
    return tarjetas or list(FORMULARIO_FIJO)


PISTA_POR_DEFECTO = "Aplica la regla del Formulario de la lámina anterior."

_REEMPLAZOS_GLIFOS: dict[str, str] = {
    "⇒": "→",
    "⇔": "↔",
    "ℝ": "R",
    "ℤ": "Z",
    "ℕ": "N",
    "ℚ": "Q",
    # La ✗ y la ✓ del aviso de error no existen en Montserrat: sin sustituto se borraban y la tarjeta
    # quedaba en «Error típico» a secas. La × y la √ son lo más cerca que se llega a una cruz y a un tilde.
    "✗": "×",
    "✘": "×",
    "✓": "√",
    "✔": "√",
    "θ": "theta",
    "ω": "omega",
    # σ τ ζ ∪ ∩ salen de guiones reales (Mohr, amortiguamiento, Venn) y no tienen forma corta posible:
    # se escribe el nombre de la letra o de la operación, igual que ya se hace con θ → «theta».
    "σ": "sigma",
    "τ": "tau",
    "ζ": "zeta",
    "∪": "unión",
    "∩": "intersección",
    "⟹": "→",
}
# ⁻ ⁺ ₙ y ˣ no tienen glifo, pero cambiarlos uno por uno escribía otra operación: «2⁻³» salía «2-3»
# y dejaba al lado una ³ que sí existe. La racha entera pasa a notación de calculadora («2^-3»), que
# es como se teclea en la máquina; ² ³ y los subíndices ₀₉ existen y se dejan solos si nada cae.
_SUPER_ASCII = {
    "⁰": "0", "¹": "1", "²": "2", "³": "3", "⁴": "4",
    "⁵": "5", "⁶": "6", "⁷": "7", "⁸": "8", "⁹": "9",
    "⁺": "+", "⁻": "-", "ⁿ": "n", "ˣ": "x",
}
_SUB_ASCII = {chr(0x2080 + d): str(d) for d in range(10)} | {"ₙ": "n"}
_CACHE_GLIFOS: dict[tuple[str, str], bool] = {}
_CACHE_NOTDEF: dict[str, bytes] = {}


def glifo_en_fuente(fuente: ImageFont.FreeTypeFont, caracter: str) -> bool:
    """Devuelve False cuando ``caracter`` cae en la cajita ``.notdef`` de ``fuente``."""
    if not caracter or caracter in ("\n", "\r", "\t") or caracter == " ":
        return True
    ruta = str(getattr(fuente, "path", id(fuente)))
    clave = (ruta, caracter)
    if clave in _CACHE_GLIFOS:
        return _CACHE_GLIFOS[clave]
    sonda = ImageFont.truetype(fuente.path, 32) if getattr(fuente, "path", None) else fuente
    if ruta not in _CACHE_NOTDEF:
        im_nd = Image.new("L", (80, 80), 0)
        ImageDraw.Draw(im_nd).text((10, 10), "\ue123", font=sonda, fill=255)
        _CACHE_NOTDEF[ruta] = im_nd.tobytes()
    im_ch = Image.new("L", (80, 80), 0)
    ImageDraw.Draw(im_ch).text((10, 10), caracter, font=sonda, fill=255)
    existe = im_ch.tobytes() != _CACHE_NOTDEF[ruta]
    _CACHE_GLIFOS[clave] = existe
    return existe


def _rachas_a_ascii(texto: str, fuente: ImageFont.FreeTypeFont) -> str:
    """Pasa a ``^``/``_`` las rachas de super o subíndices en que algún carácter no tiene glifo.

    Solo se toca la racha que pierde algo: «a⁰ = 1» y «x₁» conservan su escritura bonita.
    """
    def racha_desde(inicio: int, mapa: dict[str, str]) -> tuple[str, int]:
        fin = inicio
        while fin < len(texto) and texto[fin] in mapa:
            fin += 1
        racha = texto[inicio:fin]
        if all(glifo_en_fuente(fuente, c) for c in racha):
            return racha, fin
        return prefijo + "".join(mapa[c] for c in racha), fin

    salida: list[str] = []
    i = 0
    while i < len(texto):
        for prefijo, mapa in (("^", _SUPER_ASCII), ("_", _SUB_ASCII)):
            if texto[i] in mapa:
                texto_nuevo, i = racha_desde(i, mapa)
                salida.append(texto_nuevo)
                break
        else:
            salida.append(texto[i])
            i += 1
    return "".join(salida)


def sin_glifos_faltantes(texto: str, fuente: ImageFont.FreeTypeFont) -> str:
    """Sanea caracteres dinámicos del guion que la fuente no tenga para que jamás salga ``.notdef``."""
    if not texto:
        return ""
    partes: list[str] = []
    for ch in _rachas_a_ascii(texto, fuente):
        if ord(ch) < 128 or ch in ("\n", "\r", "\t") or glifo_en_fuente(fuente, ch):
            partes.append(ch)
            continue
        sustituto = _REEMPLAZOS_GLIFOS.get(ch, "")
        if sustituto and all(ord(c) < 128 or glifo_en_fuente(fuente, c) for c in sustituto):
            partes.append(sustituto)
    limpio = "".join(partes)
    return "\n".join(" ".join(linea.split()) for linea in limpio.splitlines()).strip()


PESOS_IMPRIMIDOS = ("black", "extra", "semi", "med")
_FUENTES_DE_SONDEO: dict[str, ImageFont.FreeTypeFont] = {}


def _pesos_disponibles() -> list[ImageFont.FreeTypeFont]:
    """Las cuatro Montserrat con que se pisan láminas, PDF y portada, cargadas una sola vez."""
    if not _FUENTES_DE_SONDEO:
        fuentes = _fuentes()
        _FUENTES_DE_SONDEO.update({p: ImageFont.truetype(fuentes[p], 24) for p in PESOS_IMPRIMIDOS})
    return [_FUENTES_DE_SONDEO[p] for p in PESOS_IMPRIMIDOS]


def _se_imprime(caracter: str, pesos: list[ImageFont.FreeTypeFont]) -> bool:
    """True si el carácter (o el sustituto con que el saneador lo reemplaza) tiene glifo en todos los pesos."""
    if all(glifo_en_fuente(f, caracter) for f in pesos):
        return True
    if caracter in _SUPER_ASCII or caracter in _SUB_ASCII:
        return True  # la racha se reescribe entera a notación de calculadora, siempre sale en ASCII
    sustituto = _REEMPLAZOS_GLIFOS.get(caracter, "")
    return bool(sustituto) and all(glifo_en_fuente(f, c) for f in pesos for c in sustituto)


def glifos_perdidos(texto: str) -> list[str]:
    """Los caracteres que jamás van a salir en la lámina: ni la fuente los tiene ni hay sustituto."""
    if not texto:
        return []
    try:
        pesos = _pesos_disponibles()
    except OSError:
        return []  # sin tipografías no hay nada que afirmar; las pruebas de dibujo se saltan igual
    perdidos: list[str] = []
    for ch in texto:
        if ord(ch) < 128 or ch in ("\n", "\r", "\t") or ch in perdidos:
            continue
        if not _se_imprime(ch, pesos):
            perdidos.append(ch)
    return perdidos


def pista_del_acertijo(guion: Guion) -> str:
    """La pista de la lámina 8 guía el acertijo nuevo sin filtrar ``guion.resultado.texto``.

    La verificación no sirve: comprueba el ejercicio que el video acaba de resolver, no el acertijo que la
    lámina plantea, así que responderla dejaba una pista contradictoria con la pregunta de arriba.
    """
    if guion.reto and getattr(guion.reto, "pista", None) and guion.reto.pista.strip():
        return guion.reto.pista.strip()
    if guion.contenido and guion.contenido.objetivo and guion.contenido.objetivo.strip():
        return guion.contenido.objetivo.strip()
    return PISTA_POR_DEFECTO


def _fuentes() -> dict[str, str]:
    """Rutas a las tipografías del sistema."""
    base = raiz_proyecto() / "src/tpi_videos/assets/fuentes"
    if not base.exists():
        base = Path("/Users/documentos/Downloads/tuprofeindustrial-videos/src/tpi_videos/assets/fuentes")
    return {
        "black": str(base / "Montserrat-Black.ttf"),
        "extra": str(base / "Montserrat-ExtraBold.ttf"),
        "semi": str(base / "Montserrat-SemiBold.ttf"),
        "med": str(base / "Montserrat-Medium.ttf"),
        "caveat": str(base / "Caveat-Bold.ttf"),
    }


def _logo_oficial(tamano: int = 56) -> Image.Image:
    """Carga y redimensiona el logo oficial de la marca."""
    candidatos = [
        raiz_proyecto() / "mis_ajustes/stickers/logo.png",
        Path("/Users/documentos/Downloads/tuprofeindustrial-videos/mis_ajustes/stickers/logo.png"),
        raiz_proyecto() / "src/tpi_videos/assets/logo.png",
    ]
    for ruta in candidatos:
        if ruta.exists():
            im = Image.open(ruta).convert("RGBA")
            return im.resize((tamano, tamano), Image.Resampling.LANCZOS)
    
    # Fallback si no se encuentra imagen
    fallback = Image.new("RGBA", (tamano, tamano), (8, 118, 117, 255))
    d_f = ImageDraw.Draw(fallback)
    d_f.ellipse([0, 0, tamano, tamano], fill=(8, 118, 117, 255))
    return fallback


class _DibujoConGlifos:
    """Envuelve ``ImageDraw`` para que ningún texto dinámico del guion imprima cajitas ``.notdef``."""

    def __init__(self, base: ImageDraw.ImageDraw) -> None:
        self._base = base

    def __getattr__(self, nombre: str) -> Any:
        return getattr(self._base, nombre)

    def text(self, xy: Any, text: str, *args: Any, **kwargs: Any) -> Any:
        fuente = kwargs.get("font")
        if isinstance(fuente, ImageFont.FreeTypeFont):
            text = sin_glifos_faltantes(text, fuente)
        return self._base.text(xy, text, *args, **kwargs)

    def multiline_text(self, xy: Any, text: str, *args: Any, **kwargs: Any) -> Any:
        fuente = kwargs.get("font")
        if isinstance(fuente, ImageFont.FreeTypeFont):
            text = sin_glifos_faltantes(text, fuente)
        return self._base.multiline_text(xy, text, *args, **kwargs)

    def textlength(self, text: str, *args: Any, **kwargs: Any) -> float:
        fuente = kwargs.get("font")
        if isinstance(fuente, ImageFont.FreeTypeFont):
            text = sin_glifos_faltantes(text, fuente)
        return self._base.textlength(text, *args, **kwargs)


def _crear_lienzo_base() -> tuple[Image.Image, Any]:
    """Lienzo blanco técnico con sutil textura de fondo."""
    im = Image.new("RGBA", (ANCHO, ALTO), COLOR_BG)
    d = _DibujoConGlifos(ImageDraw.Draw(im))
    return im, d


def _dibujar_cabecera(
    im: Image.Image,
    d: ImageDraw.ImageDraw,
    f_extra: Callable,
    f_semi: Callable,
    seccion: str = "INGENIERÍA APLICADA · PAES Y CÁLCULO",
    badge: str = "PAES M1 · DEMRE",
) -> None:
    """Cabecera unificada institucional con logo de marca."""
    # Logo
    logo = _logo_oficial(54)
    im.paste(logo, (95, 60), logo)

    # Textos de marca
    d.text((165, 75), "TU PROFE INDUSTRIAL", font=f_extra(20), fill=COLOR_DARK, anchor="lm")
    d.text((165, 100), seccion, font=f_semi(13), fill=COLOR_MUTED, anchor="lm")

    # Pill badge en esquina derecha (Dentro de zona segura)
    d.rounded_rectangle([ANCHO - 315, 68, ANCHO - 95, 108], radius=18, fill=COLOR_TEAL_TINT, outline=(8, 118, 117, 80), width=1)
    d.text((ANCHO - 205, 88), badge, font=f_extra(13), fill=COLOR_TEAL, anchor="mm")

    # Línea divisoria técnica
    d.line([(95, 135), (ANCHO - 95, 135)], fill=COLOR_LINE, width=1)


def _dibujar_pie(
    d: ImageDraw.ImageDraw,
    f_extra: Callable,
    f_semi: Callable,
    actual: int,
    total: int = 8,
) -> None:
    """Pie de página técnico con indicador de avance y llamado al swipe."""
    # Línea técnica inferior
    d.line([(95, ALTO - 100), (ANCHO - 95, ALTO - 100)], fill=COLOR_LINE, width=1)

    # Marca
    d.text((95, ALTO - 60), "@tuprofeindustrial", font=f_semi(18), fill=COLOR_MUTED, anchor="lm")

    # Paginador central técnico
    d.text((ANCHO // 2, ALTO - 60), f"LÁMINA {actual} DE {total}", font=f_extra(14), fill=COLOR_MUTED, anchor="mm")

    # Botón Desliza o Comenta (dentro de zona segura)
    if actual < total:
        d.rounded_rectangle([ANCHO - 245, ALTO - 80, ANCHO - 95, ALTO - 40], radius=20, fill=COLOR_TEAL_TINT, outline=(8, 118, 117, 80), width=1)
        d.text((ANCHO - 170, ALTO - 60), "DESLIZA >>", font=f_extra(15), fill=COLOR_TEAL, anchor="mm")
    else:
        d.rounded_rectangle([ANCHO - 245, ALTO - 80, ANCHO - 95, ALTO - 40], radius=20, fill=COLOR_TEAL)
        d.text((ANCHO - 170, ALTO - 60), "COMENTA >>", font=f_extra(15), fill=(255, 255, 255), anchor="mm")


def crear_carrusel(carpeta: Path, guion: Guion) -> list[Path]:
    """Genera las 9 láminas 4:5 del carrusel educativo para Instagram y TikTok.
    
    Arquitectura Calibrada 2026:
    1. Portada con zona segura 3:4 (márgenes laterales de 95px).
    2. Segundo Gancho autónomo (Mecánica Re-serve del feed).
    3. Pregunta oficial del DEMRE y variables analizadas.
    4. Paso 1 formal detallado.
    5. Pasos 2 y 3 con solución final verificada.
    6. Estrategia de descarte rápido en 15 segundos.
    7. Formulario de bolsillo / Chuleta resumen (Save Magnet).
    8. Acertijo / reto comunitario (+36% comentarios).
    9. CTA por DM con palabra clave (+202% comentarios), sin precios en pantalla.
    """
    f = _fuentes()
    f_black = lambda sz: ImageFont.truetype(f["black"], sz)
    f_extra = lambda sz: ImageFont.truetype(f["extra"], sz)
    f_semi = lambda sz: ImageFont.truetype(f["semi"], sz)
    f_med = lambda sz: ImageFont.truetype(f["med"], sz)
    f_caveat = lambda sz: ImageFont.truetype(f["caveat"], sz)

    salida_carrusel = carpeta / "carrusel"
    if salida_carrusel.exists():
        for old_f in salida_carrusel.glob("*.png"):
            try:
                old_f.unlink()
            except OSError:
                pass
    salida_carrusel.mkdir(parents=True, exist_ok=True)
    rutas: list[Path] = []

    materia_tag = "PAES M1 · DEMRE" if "paes" in guion.titulo.lower() else f"CERTAMEN · {guion.materia.upper()}"
    TOTAL_SLIDES = 9

    # ──────────────────────────────────────────────────────────────────────────
    # LÁMINA 1: PORTADA // HOJA DE DESARROLLO (ZONA SEGURA 3:4)
    # ──────────────────────────────────────────────────────────────────────────
    im1, d1 = _crear_lienzo_base()
    _dibujar_cabecera(im1, d1, f_extra, f_semi, "INGENIERÍA APLICADA · PAES Y CÁLCULO", materia_tag)

    # Título y Sección (Márgenes a 95px para no cortar en grid 3:4)
    d1.text((95, 185), "01 // HOJA DE DESARROLLO", font=f_extra(18), fill=COLOR_TEAL, anchor="lm")
    tit_clean = guion.titulo.replace("\n", " ").strip().upper()
    if len(tit_clean) > 30:
        palabras = tit_clean.split()
        mitad = len(palabras) // 2
        l1 = " ".join(palabras[:mitad])
        l2 = " ".join(palabras[mitad:])
        d1.text((95, 230), l1, font=f_black(38), fill=COLOR_DARK, anchor="lm")
        d1.text((95, 275), l2, font=f_black(38), fill=COLOR_DARK, anchor="lm")
    else:
        d1.text((95, 245), tit_clean, font=f_black(44), fill=COLOR_DARK, anchor="lm")
    d1.text((95, 325), f"«{guion.gancho.texto[:48]}»", font=f_med(23), fill=COLOR_MUTED, anchor="lm")

    # Fórmula Central Destacada (Con barra de acento Teal)
    eq_y = 410
    d1.rounded_rectangle([95, eq_y - 28, 101, eq_y + 28], radius=3, fill=COLOR_TEAL)
    formula_clean = _limpiar_tex(guion.resultado.tex or guion.resultado.texto or "Ecuación Fundamental")
    if len(formula_clean) > 22:
        d1.text((120, eq_y), formula_clean[:30], font=f_black(32), fill=COLOR_DARK, anchor="lm")
    else:
        d1.text((120, eq_y), formula_clean, font=f_black(38), fill=COLOR_DARK, anchor="lm")
    d1.text((ANCHO - 95, eq_y), "MÉTODO DIRECTO", font=f_extra(18), fill=COLOR_TEAL, anchor="rm")

    # Marco técnico de diagrama
    d1.rounded_rectangle([95, 485, ANCHO - 95, 915], radius=16, fill=(255, 255, 255, 240), outline=COLOR_LINE, width=1)
    
    # Ejes coordenados técnicos
    d1.line([(190, 840), (890, 840)], fill=COLOR_MUTED_LIGHT, width=2)
    d1.text((910, 840), "X", font=f_semi(18), fill=COLOR_MUTED, anchor="lm")
    d1.line([(330, 880), (330, 530)], fill=COLOR_MUTED_LIGHT, width=2)
    d1.text((330, 510), "Y", font=f_semi(18), fill=COLOR_MUTED, anchor="mm")

    # Curva matemática de precisión
    pts = []
    for i in range(50):
        xv = 210 + i * 13
        t = (xv - 540) / 180.0
        yv = int(600 + t * t * 140)
        if 530 <= yv <= 850:
            pts.append((xv, yv))
    
    if len(pts) > 1:
        for i in range(len(pts) - 1):
            d1.line([pts[i], pts[i+1]], fill=(8, 118, 117, 40), width=10)
        for i in range(len(pts) - 1):
            d1.line([pts[i], pts[i+1]], fill=COLOR_TEAL, width=4)

    # Punto Vértice
    vx, vy = 540, 600
    d1.ellipse([vx - 7, vy - 7, vx + 7, vy + 7], fill=COLOR_TEAL)
    d1.ellipse([vx - 14, vy - 14, vx + 14, vy + 14], outline=COLOR_TEAL, width=2)
    d1.text((vx + 20, vy - 10), "Punto Crítico V(x, y)", font=f_extra(20), fill=COLOR_DARK, anchor="lm")
    d1.text((vx + 20, vy + 15), "VÉRTICE / SOLUCIÓN", font=f_semi(14), fill=COLOR_TEAL, anchor="lm")

    # Criterio Rápido
    d1.line([(95, 960), (ANCHO - 95, 960)], fill=COLOR_LINE, width=1)
    d1.text((95, 995), "EL CRITERIO DE RESOLUCIÓN INMEDIATA", font=f_extra(17), fill=COLOR_TEAL, anchor="lm")

    d1.rounded_rectangle([95, 1035, 135, 1065], radius=6, fill=COLOR_TEAL_TINT)
    d1.text((115, 1050), "01", font=f_extra(14), fill=COLOR_TEAL, anchor="mm")
    d1.text((150, 1050), "Pauta Oficial:", font=f_extra(20), fill=COLOR_DARK, anchor="lm")
    d1.text((310, 1050), "Identifica variables clave y descarta opciones trampa.", font=f_med(19), fill=COLOR_DARK, anchor="lm")

    d1.rounded_rectangle([95, 1090, 135, 1120], radius=6, fill=COLOR_TEAL_TINT)
    d1.text((115, 1105), "02", font=f_extra(14), fill=COLOR_TEAL, anchor="mm")
    d1.text((150, 1105), "Algoritmo:", font=f_extra(20), fill=COLOR_DARK, anchor="lm")
    d1.text((310, 1105), "Aplica la propiedad directa en 3 pasos ordenados.", font=f_med(19), fill=COLOR_DARK, anchor="lm")

    d1.rounded_rectangle([95, 1145, 135, 1175], radius=6, fill=COLOR_TEAL_TINT)
    d1.text((115, 1160), "03", font=f_extra(14), fill=COLOR_TEAL, anchor="mm")
    d1.text((150, 1160), "Garantía:", font=f_extra(20), fill=COLOR_DARK, anchor="lm")
    d1.text((310, 1160), "Comprueba el resultado sin perder tiempo en la prueba.", font=f_med(19), fill=COLOR_DARK, anchor="lm")

    _dibujar_pie(d1, f_extra, f_semi, 1, TOTAL_SLIDES)
    p1 = salida_carrusel / "slide_01_portada.png"
    im1.convert("RGB").save(p1, quality=95)
    rutas.append(p1)

    # ──────────────────────────────────────────────────────────────────────────
    # LÁMINA 2: EL SEGUNDO GANCHO // MECÁNICA RE-SERVE DEL ALGORITMO
    # ──────────────────────────────────────────────────────────────────────────
    im2, d2 = _crear_lienzo_base()
    _dibujar_cabecera(im2, d2, f_extra, f_semi, "SEGUNDA OPORTUNIDAD · ALERTA DEMRE", "CAZABOBOS")

    d2.text((95, 185), "02 // EL SEGUNDO GANCHO DE RETENCIÓN", font=f_extra(18), fill=COLOR_ERROR, anchor="lm")
    d2.text((95, 240), "¿DÓNDE CAE EL 85%?", font=f_black(48), fill=COLOR_DARK, anchor="lm")

    # Banner Rojo Cazabobos
    d2.rounded_rectangle([95, 305, ANCHO - 95, 590], radius=18, fill=COLOR_ERROR_TINT, outline=(252, 165, 165, 220), width=2)
    d2.rounded_rectangle([95, 305, 103, 590], radius=4, fill=COLOR_ERROR)
    d2.text((130, 345), "ALERTA · LA TRAMPA CLÁSICA DE ESTE CONTENIDO", font=f_extra(18), fill=COLOR_ERROR, anchor="lm")
    
    error_txt1 = "El error más costoso en el ensayo es resolver por tanteo o aplicar fórmulas largas."
    error_txt2 = "Los estudiantes olvidan las propiedades simétricas o tropiezan con los signos negativos."
    error_txt3 = "Resultado: 3 minutos perdidos y una alternativa distractora marcada."
    d2.text((130, 400), error_txt1, font=f_semi(22), fill=COLOR_DARK, anchor="lm")
    d2.text((130, 445), error_txt2, font=f_med(20), fill=COLOR_DARK, anchor="lm")
    d2.text((130, 510), error_txt3, font=f_extra(20), fill=COLOR_ERROR, anchor="lm")

    # Tarjeta de Principio de Ingeniería
    d2.rounded_rectangle([95, 630, ANCHO - 95, 915], radius=18, fill=(255, 255, 255, 240), outline=COLOR_LINE, width=1)
    d2.rounded_rectangle([95, 630, 103, 915], radius=4, fill=COLOR_TEAL)
    d2.text((130, 670), "CLAVE · EL PRINCIPIO DE INGENIERÍA QUE TE SALVA", font=f_extra(18), fill=COLOR_TEAL, anchor="lm")
    
    ing_txt1 = "Todo ejercicio del DEMRE tiene un atajo analítico exacto."
    ing_txt2 = "Si conoces la definición formal, no necesitas hacer 10 líneas de álgebra pesada."
    ing_txt3 = "Regla de Oro: Analiza la estructura antes de operar mecánicamente."
    d2.text((130, 725), ing_txt1, font=f_semi(22), fill=COLOR_DARK, anchor="lm")
    d2.text((130, 770), ing_txt2, font=f_med(20), fill=COLOR_DARK, anchor="lm")
    d2.text((130, 835), ing_txt3, font=f_extra(20), fill=COLOR_TEAL, anchor="lm")

    # Barra de Tiempo
    d2.rounded_rectangle([95, 955, ANCHO - 95, 1160], radius=16, fill=COLOR_TEAL_TINT, outline=(8, 118, 117, 80), width=1)
    d2.text((125, 995), "TIEMPO · COMPARATIVA OFICIAL", font=f_extra(18), fill=COLOR_TEAL, anchor="lm")
    d2.text((125, 1045), "Tiempo promedio asignado por el DEMRE: 2 minutos con 15 segundos.", font=f_semi(21), fill=COLOR_DARK, anchor="lm")
    d2.text((125, 1090), "Con el método @tuprofeindustrial: Resuélvelo en MENOS DE 30 SEGUNDOS.", font=f_extra(21), fill=COLOR_DARK, anchor="lm")

    _dibujar_pie(d2, f_extra, f_semi, 2, TOTAL_SLIDES)
    p2 = salida_carrusel / "slide_02_segundo_gancho.png"
    im2.convert("RGB").save(p2, quality=95)
    rutas.append(p2)

    # ──────────────────────────────────────────────────────────────────────────
    # LÁMINA 3: ENUNCIADO OFICIAL // SIMULADOR DE EXAMEN
    # ──────────────────────────────────────────────────────────────────────────
    im3, d3 = _crear_lienzo_base()
    _dibujar_cabecera(im3, d3, f_extra, f_semi, "SIMULADOR DE EXAMEN · DEMRE M1/M2", "ENUNCIADO REAL")

    d3.text((95, 185), "03 // EL ENUNCIADO DE PRUEBA", font=f_extra(18), fill=COLOR_TEAL, anchor="lm")
    d3.text((95, 240), "PREGUNTA OFICIAL", font=f_black(48), fill=COLOR_DARK, anchor="lm")

    # Tarjeta de enunciado
    d3.rounded_rectangle([95, 305, ANCHO - 95, 680], radius=18, fill=(255, 255, 255, 240), outline=COLOR_LINE, width=1)
    d3.rounded_rectangle([95, 305, 103, 680], radius=4, fill=COLOR_TEAL)
    d3.text((130, 345), "TEXTO DEL PROBLEMA", font=f_extra(17), fill=COLOR_TEAL, anchor="lm")

    palabras = guion.enunciado.texto.split(" ")
    lineas = []
    curr = []
    for w in palabras:
        curr.append(w)
        if len(" ".join(curr)) > 35:
            lineas.append(" ".join(curr))
            curr = []
    if curr:
        lineas.append(" ".join(curr))

    y_t = 400
    for l in lineas[:4]:
        d3.text((130, y_t), l, font=f_semi(24), fill=COLOR_DARK, anchor="lm")
        y_t += 44

    if hasattr(guion.enunciado, "tex") and guion.enunciado.tex:
        tex_c = _limpiar_tex(guion.enunciado.tex)
        d3.text((130, y_t + 20), tex_c, font=f_black(30), fill=COLOR_TEAL, anchor="lm")

    # Variables y datos clave identificados
    d3.rounded_rectangle([95, 720, ANCHO - 95, 960], radius=18, fill=(255, 255, 255, 240), outline=COLOR_LINE, width=1)
    d3.rounded_rectangle([95, 720, 103, 960], radius=4, fill=COLOR_TEAL)
    d3.text((130, 760), "DATOS · VARIABLES EXTRAÍDAS", font=f_extra(17), fill=COLOR_TEAL, anchor="lm")

    if guion.datos:
        y_dat = 810
        for dat in guion.datos[:2]:
            d3.text((130, y_dat), f"• {_limpiar_tex(dat.tex)}", font=f_extra(22), fill=COLOR_DARK, anchor="lm")
            if dat.voz:
                d3.text((130, y_dat + 32), dat.voz[:65], font=f_med(18), fill=COLOR_MUTED, anchor="lm")
            y_dat += 70
    else:
        d3.text((130, 820), "• Identificación de coeficientes y magnitudes relevantes.", font=f_semi(21), fill=COLOR_DARK, anchor="lm")
        d3.text((130, 870), "• Criterio analítico: No graficar a ciegas en la prueba.", font=f_semi(21), fill=COLOR_TEAL, anchor="lm")

    # Caja de pauta
    d3.rounded_rectangle([95, 1000, ANCHO - 95, 1160], radius=16, fill=COLOR_TEAL_TINT, outline=(8, 118, 117, 80), width=1)
    d3.text((125, 1040), "PAUTA DE ACCIÓN INMEDIATA", font=f_extra(17), fill=COLOR_TEAL, anchor="lm")
    d3.text((125, 1090), "Desliza para ver el primer movimiento de resolución paso a paso >>", font=f_semi(21), fill=COLOR_DARK, anchor="lm")

    _dibujar_pie(d3, f_extra, f_semi, 3, TOTAL_SLIDES)
    p3 = salida_carrusel / "slide_03_enunciado.png"
    im3.convert("RGB").save(p3, quality=95)
    rutas.append(p3)

    # ──────────────────────────────────────────────────────────────────────────
    # LÁMINA 4: PROCEDIMIENTO FORMAL // PASO 1 DETALLADO
    # ──────────────────────────────────────────────────────────────────────────
    im4, d4 = _crear_lienzo_base()
    _dibujar_cabecera(im4, d4, f_extra, f_semi, "DESARROLLO FORMAL · PASO 1", "PRIMER MOVIMIENTO")

    p1_data = guion.pasos[0] if guion.pasos else None
    tit_p1 = (p1_data.nota if p1_data else "PRIMER MOVIMIENTO").upper()
    d4.text((95, 185), "04 // PROCEDIMIENTO FORMAL · PASO 1", font=f_extra(18), fill=COLOR_TEAL, anchor="lm")
    d4.text((95, 240), tit_p1[:36], font=f_black(44), fill=COLOR_DARK, anchor="lm")

    # Gran tarjeta central con la fórmula de Paso 1
    d4.rounded_rectangle([95, 305, ANCHO - 95, 620], radius=18, fill=(255, 255, 255, 240), outline=COLOR_LINE, width=1)
    d4.rounded_rectangle([95, 305, 103, 620], radius=4, fill=COLOR_TEAL)
    d4.text((130, 350), "OPERACIÓN MATEMÁTICA", font=f_extra(18), fill=COLOR_TEAL, anchor="lm")
    
    tex_p1 = _limpiar_tex(p1_data.tex if p1_data else "Operación fundamental")
    d4.text((ANCHO // 2, 450), tex_p1, font=f_black(38), fill=COLOR_DARK, anchor="mm")
    d4.rounded_rectangle([ANCHO // 2 - 180, 520, ANCHO // 2 + 180, 570], radius=12, fill=COLOR_TEAL_TINT)
    d4.text((ANCHO // 2, 545), "PLANTEAMIENTO RIGUROSO", font=f_extra(16), fill=COLOR_TEAL, anchor="mm")

    # Explicación táctica
    d4.rounded_rectangle([95, 660, ANCHO - 95, 930], radius=18, fill=(255, 255, 255, 240), outline=COLOR_LINE, width=1)
    d4.rounded_rectangle([95, 660, 103, 930], radius=4, fill=COLOR_TEAL)
    d4.text((130, 700), "ANÁLISIS · POR QUÉ ESTE PASO ES CLAVE", font=f_extra(18), fill=COLOR_TEAL, anchor="lm")
    
    voz_p1 = p1_data.voz if p1_data else "Aplica el orden algebraico sin omitir variables ni signos."
    d4.text((130, 760), f"• {voz_p1[:75]}", font=f_semi(22), fill=COLOR_DARK, anchor="lm")
    d4.text((130, 810), "• Nunca te saltes el orden de operaciones ni los paréntesis.", font=f_med(20), fill=COLOR_MUTED, anchor="lm")
    alerta_examen = (
        "• En la PAES, un signo mal copiado arruina todo el puntaje."
        if "paes" in guion.titulo.lower()
        else "• En el certamen, olvidar una restricción anula el puntaje del desarrollo."
    )
    d4.text((130, 860), alerta_examen, font=f_semi(20), fill=COLOR_ERROR, anchor="lm")

    # Caja de transición
    d4.rounded_rectangle([95, 970, ANCHO - 95, 1160], radius=16, fill=COLOR_TEAL_TINT, outline=(8, 118, 117, 80), width=1)
    d4.text((125, 1010), "SIGUIENTE ETAPA >>", font=f_extra(18), fill=COLOR_TEAL, anchor="lm")
    d4.text((125, 1060), "Desliza para ver el desenlace formal y la solución verificada >>", font=f_semi(21), fill=COLOR_DARK, anchor="lm")

    _dibujar_pie(d4, f_extra, f_semi, 4, TOTAL_SLIDES)
    p4 = salida_carrusel / "slide_04_paso_1.png"
    im4.convert("RGB").save(p4, quality=95)
    rutas.append(p4)

    # ──────────────────────────────────────────────────────────────────────────
    # LÁMINA 5: RESOLUCIÓN FORMAL // PASO 2, 3 Y RESULTADO
    # ──────────────────────────────────────────────────────────────────────────
    im5, d5 = _crear_lienzo_base()
    _dibujar_cabecera(im5, d5, f_extra, f_semi, "DESARROLLO FORMAL · RESOLUCIÓN", "DESENLACE")

    d5.text((95, 185), "05 // PROCEDIMIENTO FORMAL · FINAL", font=f_extra(18), fill=COLOR_TEAL, anchor="lm")
    d5.text((95, 240), "RESOLUCIÓN Y RESULTADO", font=f_black(44), fill=COLOR_DARK, anchor="lm")

    # Paso 2 y 3 en dos tarjetas compactas
    pasos_restantes = guion.pasos[1:3] if len(guion.pasos) > 1 else guion.pasos[:1]
    y_p = 305
    for idx_p, p_dat in enumerate(pasos_restantes, 2):
        d5.rounded_rectangle([95, y_p, ANCHO - 95, y_p + 195], radius=16, fill=(255, 255, 255, 240), outline=COLOR_LINE, width=1)
        d5.rounded_rectangle([95, y_p, 103, y_p + 195], radius=4, fill=COLOR_TEAL)
        
        t_paso = (p_dat.nota or f"PASO {idx_p}").upper()
        d5.text((130, y_p + 32), f"PASO {idx_p} · {t_paso[:38]}", font=f_extra(16), fill=COLOR_TEAL, anchor="lm")
        d5.text((130, y_p + 85), _limpiar_tex(p_dat.tex)[:40], font=f_black(28), fill=COLOR_DARK, anchor="lm")
        d5.text((130, y_p + 140), f"• {p_dat.voz[:70]}", font=f_med(18), fill=COLOR_MUTED, anchor="lm")
        y_p += 225

    # Tarjeta de Solución Oficial Verificada
    d5.rounded_rectangle([95, y_p + 15, ANCHO - 95, 1160], radius=18, fill=COLOR_TEAL_TINT, outline=(8, 118, 117, 120), width=2)
    d5.rounded_rectangle([95, y_p + 15, 103, 1160], radius=4, fill=COLOR_TEAL)
    d5.text((130, y_p + 55), "RESULTADO OFICIAL COMPROBADO", font=f_extra(18), fill=COLOR_TEAL, anchor="lm")
    
    res_clean = _limpiar_tex(guion.resultado.texto or guion.resultado.tex or "Solución Final")
    d5.text((130, y_p + 115), res_clean[:45], font=f_black(30), fill=COLOR_DARK, anchor="lm")
    
    verif_clean = guion.verificacion.texto if hasattr(guion, "verificacion") and guion.verificacion else "Comprobación analítica exacta."
    d5.text((130, y_p + 175), f"Comprobación: {verif_clean[:72]}", font=f_semi(19), fill=COLOR_MUTED, anchor="lm")

    _dibujar_pie(d5, f_extra, f_semi, 5, TOTAL_SLIDES)
    p5 = salida_carrusel / "slide_05_desarrollo_final.png"
    im5.convert("RGB").save(p5, quality=95)
    rutas.append(p5)

    # ──────────────────────────────────────────────────────────────────────────
    # LÁMINA 6: TÉCNICA DE DESCARTE RÁPIDO (15 SEGUNDOS)
    # ──────────────────────────────────────────────────────────────────────────
    im6, d6 = _crear_lienzo_base()
    _dibujar_cabecera(im6, d6, f_extra, f_semi, "TÉCNICAS DE MARCADO RÁPIDO · DEMRE", "DESCARTE")

    d6.text((95, 185), "06 // ESTRATEGIA DE PRUEBA", font=f_extra(18), fill=COLOR_TEAL, anchor="lm")
    d6.text((95, 240), "CÓMO DESCARTAR EN 15s", font=f_black(48), fill=COLOR_DARK, anchor="lm")

    opciones = [
        ("A", "Opción Trampa 1", "Error común al sumar en vez de restar.", False),
        ("B", "Opción Trampa 2", "Inversión de signos en el denominador.", False),
        ("C", "OPCIÓN CORRECTA", "Resultado que cumple con la definición formal.", True),
        ("D", "Opción Distractora", "Resultado obtenido si olvidas el factor cuadrático.", False),
    ]

    y_op = 310
    for letra, titulo_op, desc_op, es_correcta in opciones:
        if es_correcta:
            d6.rounded_rectangle([95, y_op, ANCHO - 95, y_op + 140], radius=14, fill=COLOR_TEAL_TINT, outline=(8, 118, 117, 120), width=2)
            d6.rounded_rectangle([95, y_op, 103, y_op + 140], radius=4, fill=COLOR_TEAL)
            d6.rounded_rectangle([125, y_op + 30, 175, y_op + 80], radius=8, fill=COLOR_TEAL)
            d6.text((150, y_op + 55), letra, font=f_black(26), fill=(255, 255, 255), anchor="mm")
            d6.text((195, y_op + 45), f"{titulo_op}  (CORRECTA)", font=f_black(22), fill=COLOR_TEAL, anchor="lm")
            d6.text((195, y_op + 85), desc_op, font=f_semi(20), fill=COLOR_DARK, anchor="lm")
        else:
            d6.rounded_rectangle([95, y_op, ANCHO - 95, y_op + 120], radius=14, fill=(255, 255, 255, 200), outline=COLOR_LINE, width=1)
            d6.rounded_rectangle([125, y_op + 25, 175, y_op + 75], radius=8, fill=(241, 245, 249))
            d6.text((150, y_op + 50), letra, font=f_black(24), fill=COLOR_MUTED, anchor="mm")
            d6.text((195, y_op + 40), f"{titulo_op}  [DESCARTADA]", font=f_extra(20), fill=(220, 38, 38), anchor="lm")
            d6.text((195, y_op + 75), desc_op, font=f_med(18), fill=COLOR_MUTED, anchor="lm")
            y_op -= 15

        y_op += 150

    # Tip de descarte
    d6.rounded_rectangle([95, 960, ANCHO - 95, 1160], radius=16, fill=(255, 255, 255, 240), outline=COLOR_LINE, width=1)
    d6.text((125, 1000), "ESTRATEGIA · REGLA DE PRUEBA", font=f_extra(17), fill=COLOR_TEAL, anchor="lm")
    d6.text((125, 1045), "Si tienes dudas entre dos opciones, evalúa con un caso particular (x = 0 o x = 1).", font=f_med(20), fill=COLOR_DARK, anchor="lm")
    d6.text((125, 1085), "Esto descarta las alternativas falsas en segundos sin rehacer el cálculo.", font=f_semi(20), fill=COLOR_DARK, anchor="lm")

    _dibujar_pie(d6, f_extra, f_semi, 6, TOTAL_SLIDES)
    p6 = salida_carrusel / "slide_06_descarte.png"
    im6.convert("RGB").save(p6, quality=95)
    rutas.append(p6)

    # ──────────────────────────────────────────────────────────────────────────
    # LÁMINA 7: EL FORMULARIO RESUMEN DE LA UNIDAD (SAVE MAGNET)
    # ──────────────────────────────────────────────────────────────────────────
    im7, d7 = _crear_lienzo_base()
    _dibujar_cabecera(im7, d7, f_extra, f_semi, "FORMULARIO OFICIAL · DE UN VISTAZO", "FÓRMULAS CLAVE")

    d7.text((95, 185), "07 // RESUMEN DE BOLSILLO · PARA GUARDAR", font=f_extra(18), fill=COLOR_TEAL, anchor="lm")
    d7.text((95, 240), "TEOREMAS Y FÓRMULAS", font=f_black(48), fill=COLOR_DARK, anchor="lm")

    formulas_grid = formulario_de_guion(guion)

    coords = [
        (95, 305, 525, 570),
        (555, 305, ANCHO - 95, 570),
        (95, 605, 525, 870),
        (555, 605, ANCHO - 95, 870),
    ]

    for (titulo_f, cuerpo_f, nota_f), (bx0, by0, bx1, by1) in zip(formulas_grid, coords):
        d7.rounded_rectangle([bx0, by0, bx1, by1], radius=14, fill=(255, 255, 255, 240), outline=COLOR_LINE, width=1)
        d7.rounded_rectangle([bx0, by0, bx0 + 6, by1], radius=2, fill=COLOR_TEAL)
        ancho_tarjeta = bx1 - bx0 - 40
        # Se parte por palabras y con la tipografía medida: antes entraba «cuerpo_f[:26]» y la fórmula
        # larga salía cortada por la mitad, que es justo lo que no se puede leer de un formulario.
        y = by0 + 35
        for linea in _ajustar(d7, titulo_f, f_extra(18), ancho_tarjeta)[:2]:
            d7.text((bx0 + 20, y), linea, font=f_extra(18), fill=COLOR_TEAL, anchor="lm")
            y += 27
        y += 38
        for linea in _ajustar(d7, cuerpo_f, f_black(22), ancho_tarjeta)[:3]:
            d7.text((bx0 + 20, y), linea, font=f_black(22), fill=COLOR_DARK, anchor="lm")
            y += 35

        d7.line([(bx0 + 20, by1 - 50), (bx1 - 20, by1 - 50)], fill=COLOR_LINE, width=1)
        aviso = _ajustar(d7, _linea_aviso(nota_f), f_semi(14), ancho_tarjeta)
        if aviso:
            d7.text((bx0 + 20, by1 - 25), aviso[0], font=f_semi(14), fill=COLOR_MUTED, anchor="lm")

    # Banner inferior de guardado
    d7.rounded_rectangle([95, 930, ANCHO - 95, 1160], radius=16, fill=COLOR_TEAL_TINT, outline=(8, 118, 117, 90), width=1)
    d7.text((125, 970), "GUARDA ESTE CARRUSEL PARA TU REPASO", font=f_extra(18), fill=COLOR_TEAL, anchor="lm")
    d7.text((125, 1020), "Pulsa el ícono de guardar para tener esta chuleta siempre a mano.", font=f_semi(22), fill=COLOR_DARK, anchor="lm")
    d7.text((125, 1065), "Desliza a la última lámina para recibir el formulario completo en PDF >>", font=f_med(20), fill=COLOR_DARK, anchor="lm")

    _dibujar_pie(d7, f_extra, f_semi, 7, TOTAL_SLIDES)
    p7 = salida_carrusel / "slide_07_formulario.png"
    im7.convert("RGB").save(p7, quality=95)
    rutas.append(p7)

    # ──────────────────────────────────────────────────────────────────────────
    # LÁMINA 8: RETO COMUNITARIO // LLAMADO A LA ACCIÓN POR DM
    # ──────────────────────────────────────────────────────────────────────────
    # ──────────────────────────────────────────────────────────────────────────
    # LÁMINA 8: ACERTIJO DEL DÍA (IMÁN DE COMENTARIOS)
    # ──────────────────────────────────────────────────────────────────────────
    im_ac, d_ac = _crear_lienzo_base()
    _dibujar_cabecera(im_ac, d_ac, f_extra, f_semi, "DESAFÍO RÁPIDO · PIENSA ANTES DE VER", "ACERTIJO")

    d_ac.text((95, 185), "08 // ACERTIJO DEL DÍA", font=f_extra(18), fill=COLOR_TEAL, anchor="lm")
    d_ac.text((95, 240), "¿PUEDES RESOLVERLO?", font=f_black(48), fill=COLOR_DARK, anchor="lm")

    reto_texto = (
        guion.reto.texto
        if hasattr(guion, "reto") and guion.reto and guion.reto.texto
        else "¿Cuál es el resultado exacto? Déjalo en comentarios."
    )
    d_ac.rounded_rectangle([95, 315, ANCHO - 95, 760], radius=22, fill=(255, 255, 255, 252), outline=COLOR_TEAL, width=3)
    d_ac.rounded_rectangle([95, 315, 107, 760], radius=4, fill=COLOR_TEAL)
    d_ac.text((135, 365), "RETO EN 15 SEGUNDOS", font=f_extra(20), fill=COLOR_TEAL, anchor="lm")

    import textwrap
    lineas_reto = textwrap.wrap(reto_texto, width=34)[:5]
    d_ac.multiline_text(
        (135, 435),
        "\n".join(lineas_reto),
        font=f_black(34),
        fill=COLOR_DARK,
        spacing=14,
    )

    pista_txt = pista_del_acertijo(guion)
    d_ac.rounded_rectangle([95, 800, ANCHO - 95, 1020], radius=18, fill=COLOR_TEAL_TINT, outline=(8, 118, 117, 130), width=2)
    d_ac.text((135, 845), "PISTA CLAVE DEL PROFE", font=f_extra(18), fill=COLOR_TEAL, anchor="lm")
    lineas_pista = textwrap.wrap(pista_txt, width=48)[:3]
    d_ac.multiline_text((135, 885), "\n".join(lineas_pista), font=f_semi(24), fill=COLOR_DARK, spacing=10)

    d_ac.rounded_rectangle([95, 1055, ANCHO - 95, 1150], radius=16, fill=(23, 34, 40, 255))
    d_ac.text(
        (ANCHO // 2, 1102),
        "Escribe tu respuesta abajo (sin mirar los comentarios)",
        font=f_extra(21),
        fill=(45, 212, 191),
        anchor="mm",
    )

    _dibujar_pie(d_ac, f_extra, f_semi, 8, TOTAL_SLIDES)
    p_ac = salida_carrusel / "slide_08_acertijo.png"
    im_ac.convert("RGB").save(p_ac, quality=95)
    rutas.append(p_ac)

    # ──────────────────────────────────────────────────────────────────────────
    # LÁMINA 9: CTA COMUNIDAD Y DM
    # ──────────────────────────────────────────────────────────────────────────
    im8, d8 = _crear_lienzo_base()
    _dibujar_cabecera(im8, d8, f_extra, f_semi, "TU PROFE DE INGENIERÍA", "DESCARGA GRATIS")

    d8.text((95, 185), "09 // COMUNIDAD Y DM", font=f_extra(18), fill=COLOR_TEAL, anchor="lm")
    d8.text((95, 240), "¿PUDISTE CON EL ACERTIJO?", font=f_black(44), fill=COLOR_DARK, anchor="lm")

    # Tarjeta de interacción
    d8.rounded_rectangle([95, 305, ANCHO - 95, 520], radius=18, fill=(255, 255, 255, 250), outline=COLOR_LINE, width=1)
    d8.rounded_rectangle([95, 305, 103, 520], radius=4, fill=COLOR_TEAL)
    d8.text((130, 345), "GUARDA Y COMPARTE ESTE MÉTODO", font=f_extra(17), fill=COLOR_TEAL, anchor="lm")
    d8.text((130, 405), "Envíale este carrusel a tu compañero de ramo.", font=f_semi(23), fill=COLOR_DARK, anchor="lm")
    d8.text((130, 465), "→ Cuéntanos en comentarios cómo te fue con el acertijo.", font=f_extra(19), fill=COLOR_ERROR, anchor="lm")

    # Caja interactiva para DM (+202% comentarios con keyword)
    d8.rounded_rectangle([95, 550, ANCHO - 95, 800], radius=18, fill=COLOR_TEAL_TINT, outline=(8, 118, 117, 140), width=2)
    d8.rounded_rectangle([95, 550, 103, 800], radius=4, fill=COLOR_TEAL)
    d8.text((ANCHO // 2, 595), "PASO ÚNICO PARA RECIBIR EL PDF IMPRIMIBLE:", font=f_extra(18), fill=COLOR_MUTED, anchor="mm")
    
    # Botón Keyword
    d8.rounded_rectangle([220, 630, ANCHO - 220, 700], radius=16, fill=(255, 255, 255, 255), outline=COLOR_TEAL, width=2)
    d8.text((ANCHO // 2, 665), "«FORMULARIO»", font=f_black(34), fill=COLOR_TEAL, anchor="mm")
    d8.text((ANCHO // 2, 735), "Escribe «FORMULARIO» en los comentarios o por DM.", font=f_semi(20), fill=COLOR_DARK, anchor="mm")
    d8.text((ANCHO // 2, 765), "Te lo envío de forma automática e inmediata.", font=f_med(18), fill=COLOR_MUTED, anchor="mm")

    # Tarjeta de Tutorías Personalizadas (Cero precios públicos en imagen - Lección 41)
    d8.rounded_rectangle([95, 835, ANCHO - 95, 1160], radius=20, fill=(23, 34, 40, 255))
    d8.rounded_rectangle([130, 870, 480, 910], radius=12, fill=COLOR_TEAL)
    d8.text((305, 890), "TUTORÍAS PERSONALIZADAS", font=f_extra(15), fill=(255, 255, 255), anchor="mm")

    d8.text((130, 950), "MATE, FÍSICA E INGENIERÍA CON MATÍAS", font=f_black(27), fill=(255, 255, 255), anchor="lm")
    d8.text((130, 995), "Tutorías personalizadas online en todo Chile y presencial en Santiago.", font=f_semi(21), fill=(203, 213, 225), anchor="lm")
    d8.text((130, 1040), "Exámenes universitarios, nivelación de contenidos y enseñanza media.", font=f_extra(21), fill=(45, 212, 191), anchor="lm")
    d8.text((130, 1095), "Escribe «TUTORÍA» por mensaje interno para evaluar tu nivel y coordinar.", font=f_med(19), fill=(148, 163, 184), anchor="lm")

    _dibujar_pie(d8, f_extra, f_semi, 9, TOTAL_SLIDES)
    p8 = salida_carrusel / "slide_09_cta_dm.png"
    im8.convert("RGB").save(p8, quality=95)
    rutas.append(p8)

    return rutas


def crear_hoja_completa(carpeta_carrusel: Path, salida_jpg: Path) -> Path | None:
    """Genera una hoja de contacto / mosaico de todas las láminas del carrusel en alta definición."""
    slides = sorted(list(carpeta_carrusel.glob("*.png")))
    if not slides:
        return None
    n = len(slides)
    if n == 8:
        cols, rows = 4, 2
    else:
        cols = 3
        rows = (n + cols - 1) // cols

    w, h = 1080, 1350
    mosaico = Image.new("RGB", (w * cols, h * rows), (15, 23, 42))
    for idx, s_path in enumerate(slides[:cols * rows]):
        img = Image.open(s_path)
        c = idx % cols
        r = idx // cols
        mosaico.paste(img, (c * w, r * h))

    target_w = 1440 if cols == 4 else 1080
    target_h = int(target_w * (h * rows) / (w * cols))
    mosaico.resize((target_w, target_h), Image.Resampling.LANCZOS).save(salida_jpg, quality=88)
    return salida_jpg


def crear_formulario_pdf(carpeta: Path, guion: Guion) -> Path:
    """Genera el PDF imprimible (A4 / Carta) con estética de ingeniería y logo de marca."""
    f = _fuentes()
    f_black = lambda sz: ImageFont.truetype(f["black"], sz)
    f_extra = lambda sz: ImageFont.truetype(f["extra"], sz)
    f_semi = lambda sz: ImageFont.truetype(f["semi"], sz)
    f_med = lambda sz: ImageFont.truetype(f["med"], sz)
    f_caveat = lambda sz: ImageFont.truetype(f["caveat"], sz)

    # A4 a 150 DPI: 1240 x 1754
    W_A4, H_A4 = 1240, 1754
    im = Image.new("RGBA", (W_A4, H_A4), COLOR_BG)
    d = _DibujoConGlifos(ImageDraw.Draw(im))

    # Borde exterior de plano de ingeniería
    d.rectangle([35, 35, W_A4 - 35, H_A4 - 35], outline=COLOR_TEAL, width=2)
    d.rectangle([42, 42, W_A4 - 42, H_A4 - 42], outline=COLOR_LINE, width=1)

    # Cabecera con Logo
    logo = _logo_oficial(68)
    im.paste(logo, (65, 55), logo)

    d.text((150, 75), "TU PROFE INDUSTRIAL", font=f_extra(24), fill=COLOR_DARK, anchor="lm")
    d.text((150, 105), "HOJA MAESTRA DE BOLSILLO · PAES M1/M2 Y ÁLGEBRA UNIVERSITARIA", font=f_semi(15), fill=COLOR_MUTED, anchor="lm")

    # Pill
    d.rounded_rectangle([W_A4 - 320, 68, W_A4 - 65, 110], radius=18, fill=COLOR_TEAL_TINT, outline=(8, 118, 117, 100), width=1)
    d.text((W_A4 - 192, 89), "PAUTA DEMRE OFICIAL", font=f_extra(15), fill=COLOR_TEAL, anchor="mm")

    d.line([(65, 140), (W_A4 - 65, 140)], fill=COLOR_LINE, width=2)

    # Título Principal
    d.text((W_A4 // 2, 185), "FORMULARIO MAESTRO DE INGENIERÍA", font=f_black(38), fill=COLOR_DARK, anchor="mm")
    d.text((W_A4 // 2, 230), "Eje de Álgebra, Funciones y Geometría · Guía Oficial Imprimible", font=f_semi(21), fill=COLOR_MUTED, anchor="mm")

    # 4 Bloques Principales
    bloques = [
        (
            "1. FUNCIÓN CUADRÁTICA Y PARÁBOLA",
            [
                ("Forma canónica general:", "f(x) = ax² + bx + c"),
                ("Coordenada X del vértice:", "x_v = -b / (2a)   (Eje de simetría)"),
                ("Coordenada Y del vértice:", "y_v = f(x_v) = c - b² / (4a)"),
                ("Criterio de concavidad:", "a > 0: Mínimo (crece) | a < 0: Máximo (decrece)"),
            ],
            "Ojo: Si a < 0 la cresta es máxima. Jamás olvides el signo de a.",
        ),
        (
            "2. EL DISCRIMINANTE Y SUS 3 CASOS",
            [
                ("Fórmula del discriminante:", "Δ = b² - 4ac"),
                ("Caso Δ > 0 (Dos cortes):", "2 soluciones reales y distintas (Corta 2 veces)"),
                ("Caso Δ = 0 (Un corte / Tangente):", "1 solución real doble (Toca en 1 punto)"),
                ("Caso Δ < 0 (Cero cortes):", "0 soluciones reales (No toca el eje X)"),
            ],
            "Test de 5 segundos: evalúa b² - 4ac antes de aplicar toda la fórmula cuadrática.",
        ),
        (
            "3. PROPIEDADES DE LAS RAÍCES DE VIÈTE",
            [
                ("Suma de las raíces (x₁ + x₂):", "x₁ + x₂ = -b / a"),
                ("Producto de raíces (x₁ · x₂):", "x₁ · x₂ = c / a"),
                ("Diferencia de raíces (|x₁ - x₂|):", "|x₁ - x₂| = √Δ / |a|"),
                ("Reconstrucción de ecuación:", "x² - (Suma)x + (Producto) = 0"),
            ],
            "Ahorra hasta 3 minutos por pregunta al despejar parámetros k sin usar la raíz.",
        ),
        (
            "4. GEOMETRÍA 3D Y ESCALAMIENTO DE UNIDADES",
            [
                ("Conversión de áreas:", "1 m² = (100 cm)² = 10.000 cm²"),
                ("Conversión de volúmenes:", "1 m³ = (100 cm)³ = 1.000.000 cm³"),
                ("Semejanza al duplicar arista (×k):", "Lados × k  |  Áreas × k²  |  Volúmenes × k³"),
                ("Cubo con arista doble (k=2):", "Área crece 2² = 4 veces | Volumen crece 2³ = 8 veces"),
            ],
            "Trampa clásica DEMRE: el volumen NUNCA se duplica, siempre escala al cubo.",
        ),
    ]

    y_top = 280
    for titulo, items, nota_pie in bloques:
        d.rounded_rectangle([65, y_top, W_A4 - 65, y_top + 265], radius=14, fill=(255, 255, 255, 240), outline=COLOR_LINE, width=1)
        d.rounded_rectangle([65, y_top, 72, y_top + 265], radius=3, fill=COLOR_TEAL)
        d.text((95, y_top + 35), titulo, font=f_extra(20), fill=COLOR_TEAL, anchor="lm")

        y_item = y_top + 75
        for etiqueta, formula in items:
            d.text((95, y_item), etiqueta, font=f_semi(18), fill=COLOR_DARK, anchor="lm")
            d.text((450, y_item), formula, font=f_black(19), fill=COLOR_TEAL, anchor="lm")
            y_item += 38

        d.line([(95, y_top + 225), (W_A4 - 95, y_top + 225)], fill=COLOR_LINE, width=1)
        d.text((95, y_top + 245), f"Nota: {nota_pie}", font=f_caveat(20), fill=COLOR_MUTED, anchor="lm")
        y_top += 295

    # Pie institucional
    d.line([(65, H_A4 - 85), (W_A4 - 65, H_A4 - 85)], fill=COLOR_LINE, width=1)
    d.text((65, H_A4 - 50), "@tuprofeindustrial · Santiago de Chile", font=f_semi(16), fill=COLOR_MUTED, anchor="lm")
    d.text((W_A4 - 65, H_A4 - 50), "Descarga más material gratuito en tuprofeindustrial.cl", font=f_med(15), fill=COLOR_MUTED, anchor="rm")

    salida_pdf = carpeta / "formulario_maestro_ingenieria.pdf"
    im.convert("RGB").save(salida_pdf, "PDF", resolution=150.0)
    return salida_pdf
