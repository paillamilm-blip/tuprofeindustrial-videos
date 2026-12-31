"""Asesor Visual IA del motor: sincronización relato↔gráfica, LaTeX puro y ocupación de espacio 9:16.

Opera en dos niveles complementarios:
1. Diagnóstico determinista instantáneo (sin gastar cuota): detecta gráficas forzadas en ganchos o pasos
   puramente algebraicos donde la voz no menciona ninguna curva/figura, detecta comparaciones donde
   cambia la función/dominio pero la gráfica quedó repetida, detecta fórmulas planas sin ``tex:`` y
   mide en píxeles reales si algún cuadro renderizado desperdicia la mitad inferior de la escena.
2. Dirección visual multimodal con Gemini (texto YAML + ``hoja-contactos.jpg`` si ya existe render):
   propone ajustes escena por escena y, con ``aplicar_decisiones``, los escribe validados en el ``.yaml``.
"""

from __future__ import annotations

import re
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Literal

import numpy as np
import yaml
from PIL import Image
from pydantic import BaseModel, Field

from . import ia
from .entorno import escribir_atomico, raiz_proyecto
from .guion import Guion

AccionVisual = Literal["mantener", "quitar_visual", "poner_visual", "cambiar_visual", "pasar_a_tex"]

# Pistas léxicas en la locución que sí justifican mostrar un gráfico de función en ese instante.
_PISTAS_GRAFICO_EN_VOZ = re.compile(
    r"\b(?:gr[aá]fic[ao]s?|curvas?|rectas?|par[aá]bolas?|hip[eé]rbolas?|"
    r"uve|forma(?:ndo)?\s+una|planos?|ejes?|as[ií]ntotas?|pendientes?|tangentes?|"
    r"[aá]reas?|tramos?|regi[oó]n|regiones|crece|decrece|sube|baja|"
    r"corta(?:n|s)?|cortes?|v[eé]rtices?|dominios?|recorridos?|"
    r"simetr[ií]a|sim[eé]tric[ao]|proyecta(?:ndo|r)?|horizontal|vertical)\b",
    re.IGNORECASE,
)

_PATRON_RESTRICCION_POSITIVA = re.compile(
    r"(?:x\s*(?:\\ge|\\geq|>=|≥|>)\s*0|mayor(?:es)?\s+(?:o\s+igual(?:es)?\s+)?que\s+cero)",
    re.IGNORECASE,
)

_PATRON_FORMULA_PLANA = re.compile(
    r"(?:\blim\s*[\(\[]|∫|∑|∏|∂|√\s*\(|\)\s*/\s*\(|[a-zA-Z]\([a-zA-Zθ]\)\s*=|→\s*[+−\-]?∞)"
)

_PATRON_BARRAS_RELLENO = re.compile(
    r"\b(?:error|correcto|falta2ab|sumadet|binomio|inversa|sumandos|s[oó]lida|divisi[oó]n|dividir)\s+\d+\b",
    re.IGNORECASE,
)

_PATRON_NEQ_ROTO = re.compile(r"(?<![\\a-zA-Z])eq\b")


_PATRON_TRAMOS_AREA = re.compile(
    r"\b(?:positiv[ao]s?|negativ[ao]s?|dos\s+lados|ambos\s+lados|tramos?|regi[oó]n|regiones|"
    r"mayor(?:es)?\s+(?:o\s+igual(?:es)?\s+)?que|menor(?:es)?\s+(?:o\s+igual(?:es)?\s+)?que)\b",
    re.IGNORECASE,
)

_PATRON_PENDIENTE = re.compile(
    r"\b(?:pendientes?|derivadas?|recta\s+tangente|raz[oó]n\s+de\s+cambio|tasa\s+de\s+cambio)\b",
    re.IGNORECASE,
)

_PATRON_COMPONENTES_FIS = re.compile(
    r"\b(?:componentes?|descompon\w*|velocidad\s+en\s+[xy]|seno|coseno)\b",
    re.IGNORECASE,
)


class CapaAnimadaIA(BaseModel):
    tipo: Literal["flujo", "flecha", "rebalse", "trayectoria", "foco"]
    puntos: list[list[float]] = Field(default_factory=list, description="Lista de [x, y] en [0..1] para flujo/trayectoria")
    desde: list[float] = Field(default_factory=list, description="[x, y] inicial en [0..1] para flecha")
    hasta: list[float] = Field(default_factory=list, description="[x, y] final en [0..1] para flecha")
    centro: list[float] = Field(default_factory=list, description="[x, y] en [0..1] para rebalse/foco")
    zona: list[float] = Field(default_factory=list, description="[x1, y1, x2, y2] en [0..1] opcional para rebalse")
    color: str = Field(default="", description="Semántico ('agua', 'acido', 'alerta', 'acento', 'exito') o hex")
    etiqueta: str = Field(default="", description="Rótulo corto sobre la capa, ej. '340 L/s'")
    velocidad: float = Field(default=1.0, description="Factor de velocidad (> 0)")


class VisualSugeridoIA(BaseModel):
    tipo: str = Field(default="grafico_funcion", description="Tipo de visual del catálogo del motor")
    funcion: str = Field(default="", description="Expresión Python si tipo == grafico_funcion, ej. 'abs(x)'")
    eje_x: str = Field(default="x", description="Etiqueta del eje X")
    eje_y: str = Field(default="f(x)", description="Etiqueta del eje Y")
    rango: list[float] = Field(default_factory=list, description="[x_min, x_max] cuando tipo == grafico_funcion")
    movimiento: str = Field(default="", description="Opcional en grafico_funcion: '', 'tangente', 'area', 'horizontal'")
    desde: float | None = Field(default=None, description="Inicio del barrido si hay movimiento")
    hasta: float | None = Field(default=None, description="Fin del barrido si hay movimiento")
    enfocar: list[float] = Field(default_factory=list, description="Punto clave [x, y] con halo focal en el gráfico")
    hueco: list[float] = Field(default_factory=list, description="Punto abierto [x, y] si hay discontinuidad")
    anotar: list[str] = Field(default_factory=list, description="Marcas activas del visual")
    descomponer: bool | None = Field(default=None, description="En diagrama_fuerzas con ángulo, descomponer peso")
    estrategia_hibrida: str = Field(
        default="",
        description="Opcional: 'fijo_ilustracion', 'ilustracion_con_capas', o 'clip_3d'",
    )
    capas_animadas: list[CapaAnimadaIA] = Field(
        default_factory=list,
        description="Capas animadas sobre 'ilustracion' o 'clip_3d' con coordenadas normalizadas [0..1]",
    )
    escena_3d: str = Field(default="", description="Script Blender en assets/3d/ si tipo == clip_3d")
    modelo_glb: str = Field(default="", description="Modelo .glb en assets/3d/ si tipo == clip_3d")


class DecisionEscenaIA(BaseModel):
    escena: str = Field(description="Identificador exacto: 'gancho', 'enunciado', 'paso 1', 'paso 2', etc.")
    accion: AccionVisual = Field(description="Acción recomendada para esta escena")
    motivo: str = Field(description="Porqué pedagógico y espacial en una frase clara")
    visual: VisualSugeridoIA | None = Field(default=None, description="Configuración visual si accion pone o cambia")
    nuevo_texto: str = Field(default="", description="Consigna limpia en palabras si accion == pasar_a_tex")
    nuevo_tex: str = Field(default="", description="Expresión LaTeX sin $ si accion == pasar_a_tex")


class InformeAsesorIA(BaseModel):
    puntaje_visual: int = Field(ge=0, le=100, description="Calificación global 0-100 de foco, ritmo y espacio")
    resumen: str = Field(description="Síntesis ejecutiva del diagnóstico visual")
    aprovechamiento_espacio: str = Field(description="Evaluación del uso del espacio vertical 9:16 por escena")
    decisiones: list[DecisionEscenaIA] = Field(default_factory=list)


@dataclass
class MetricaEspacioCuadro:
    cobertura_vertical: float  # 0..1 del alto de la zona de trabajo ocupado entre tope y piso del contenido
    densidad_activa: float  # proporción de píxeles no-fondo en la zona de trabajo
    vacio_inferior: float  # fracción inferior de la zona de trabajo sin contenido
    desaprovechado: bool
    detalle: str = ""


@dataclass
class ResultadoAsesorVisual:
    ruta_guion: Path
    usado_ia: bool
    modelo: str
    puntaje_visual: int
    resumen: str
    aprovechamiento_espacio: str
    decisiones: list[DecisionEscenaIA] = field(default_factory=list)
    alertas_espacio: list[str] = field(default_factory=list)


def _plantilla_asesor() -> str:
    ruta = Path(__file__).parent / "plantillas" / "ia" / "asesor_visual.md"
    return ruta.read_text(encoding="utf-8")


def medir_ocupacion_cuadro(ruta_imagen: Path, *, umbral_diff: float = 36.0) -> MetricaEspacioCuadro:
    """Mide cuánto de la zona útil vertical 9:16 aprovecha realmente una escena renderizada.

    Analiza la banda de trabajo entre la cabecera (14 % superior) y los subtítulos (22 % inferior).
    Detecta el antipatrón clásico: contenido comprimido en el tercio superior con >52 % de vacío
    muerto debajo dentro de la zona de trabajo.
    """
    im = Image.open(ruta_imagen).convert("RGB")
    arr = np.asarray(im, dtype=np.float32)
    h, w, _ = arr.shape
    m = max(8, min(16, h // 40, w // 40))
    esquinas = np.concatenate(
        [
            arr[:m, :m].reshape(-1, 3),
            arr[:m, w - m :].reshape(-1, 3),
            arr[h - m :, :m].reshape(-1, 3),
            arr[h - m :, w - m :].reshape(-1, 3),
        ],
        axis=0,
    )
    fondo = np.median(esquinas, axis=0)

    y0, y1 = int(h * 0.14), int(h * 0.78)
    x0, x1 = int(w * 0.07), int(w * 0.93)
    zona = arr[y0:y1, x0:x1]
    dist = np.max(np.abs(zona - fondo), axis=2)
    mascara = dist > umbral_diff
    densidad = float(np.mean(mascara))
    alto_zona = max(1, y1 - y0)

    # Filas con al menos 1,2 % de píxeles activos (ignora partículas sueltas o ruido de compresión).
    filas_activas = np.where(np.mean(mascara, axis=1) > 0.012)[0]
    if len(filas_activas) == 0 or densidad < 0.008:
        return MetricaEspacioCuadro(
            cobertura_vertical=0.0,
            densidad_activa=round(densidad, 4),
            vacio_inferior=1.0,
            desaprovechado=False,
            detalle="Cuadro en transición o sin elementos fijos.",
        )

    primera, ultima = int(filas_activas[0]), int(filas_activas[-1])
    cobertura = (ultima - primera + 1) / alto_zona
    vacio_sup = primera / alto_zona
    vacio_inf = (alto_zona - 1 - ultima) / alto_zona

    # Desbalance claro: el contenido arranca muy arriba y deja más de la mitad inferior vacía.
    comprimido_arriba = ultima < alto_zona * 0.44 and vacio_inf > 0.56 and (vacio_inf - vacio_sup) > 0.34
    detalle = ""
    if comprimido_arriba:
        detalle = (
            f"Contenido comprimido en el {int((ultima / alto_zona) * 100)} % superior de la zona útil "
            f"con {int(vacio_inf * 100)} % de espacio vacío debajo."
        )
    return MetricaEspacioCuadro(
        cobertura_vertical=round(cobertura, 3),
        densidad_activa=round(densidad, 4),
        vacio_inferior=round(vacio_inf, 3),
        desaprovechado=comprimido_arriba,
        detalle=detalle,
    )


def _extraer_funcion_comparada(tex: str, rango_ref: list[float]) -> VisualSugeridoIA | None:
    """Si la fórmula del paso compara (√x)² = x para x ≥ 0, sugiere sqrt(x)**2 sobre el mismo marco [-a, a]
    con barrido de área en [0, a] y foco en (0, 0) para evidenciar que la rama negativa desaparece."""
    compacto = tex.replace(" ", "")
    if ("(\\sqrt{x})^2" in compacto or "\\sqrt{x}^2" in compacto) and _PATRON_RESTRICCION_POSITIVA.search(tex):
        x_izq = float(rango_ref[0]) if len(rango_ref) == 2 and rango_ref[0] < 0 else -4.0
        x_der = float(rango_ref[1]) if len(rango_ref) == 2 and rango_ref[1] > 0 else 4.0
        return VisualSugeridoIA(
            tipo="grafico_funcion",
            funcion="sqrt(x)**2",
            rango=[x_izq, x_der],
            movimiento="area",
            desde=0.0,
            hasta=x_der,
            enfocar=[0.0, 0.0],
        )
    return None


def _es_barras_relleno(vis: dict[str, Any]) -> bool:
    """Detecta gráficos de barras artificiales ('Error 1', 'Correcto 2', 'Det 1 / Orden 2 / Inversa 3')
    puestos por obligación en pasos algebraicos donde las alturas 1, 2, 3 no miden ninguna magnitud real."""
    if vis.get("tipo") != "barras":
        return False
    cats = [str(c) for c in (vis.get("categorias") or [])]
    if not cats:
        return False
    if any(_PATRON_BARRAS_RELLENO.search(c) for c in cats):
        return True
    # Si son 3 categorías enumeradas 'X 1', 'Y 2', 'Z 3' (ordinales falsos, no datos):
    nums = [m.group(1) for c in cats if (m := re.search(r"\s(\d+(?:[.,]\d+)?)\s*$", c))]
    return nums == ["1", "2", "3"]


def depurar_visuales_por_relato(datos: dict[str, Any]) -> list[DecisionEscenaIA]:
    """Limpia en frío visuales redundantes en un dict de guion según lo que realmente narra la voz.

    Se usa tanto en el diagnóstico local del asesor como al final de ``redactor.a_guion`` para que
    los guiones nuevos generados por IA nazcan sincronizados con el relato.
    """
    decisiones: list[DecisionEscenaIA] = []

    gancho = datos.get("gancho")
    if isinstance(gancho, dict):
        vis_g = gancho.get("visual")
        voz_g = str(gancho.get("voz") or "")
        if (
            isinstance(vis_g, dict)
            and vis_g.get("tipo") == "grafico_funcion"
            and not _PISTAS_GRAFICO_EN_VOZ.search(voz_g)
        ):
            decisiones.append(
                DecisionEscenaIA(
                    escena="gancho",
                    accion="quitar_visual",
                    motivo="El gancho no menciona la gráfica en la locución; quitarla centra la atención en la pregunta y la fórmula.",
                )
            )
        elif isinstance(vis_g, dict) and _es_barras_relleno(vis_g):
            decisiones.append(
                DecisionEscenaIA(
                    escena="gancho",
                    accion="quitar_visual",
                    motivo="Gráfico de barras ordinal/relleno en el gancho; sin él el titular aprovecha toda la escena.",
                )
            )
        elif isinstance(vis_g, dict) and vis_g.get("tipo") == "barras" and datos.get("molde") == "reto":
            decisiones.append(
                DecisionEscenaIA(
                    escena="gancho",
                    accion="quitar_visual",
                    motivo="En molde 'reto', mostrar las barras completas en el gancho adelanta la respuesta final antes del desafío.",
                )
            )

    enunciado = datos.get("enunciado")
    if isinstance(enunciado, dict):
        txt_e = str(enunciado.get("texto") or "")
        tex_e = str(enunciado.get("tex") or "")
        if not tex_e and _PATRON_FORMULA_PLANA.search(txt_e):
            decisiones.append(
                DecisionEscenaIA(
                    escena="enunciado",
                    accion="pasar_a_tex",
                    motivo="El enunciado tiene una expresión matemática/física en texto plano sin campo 'tex'.",
                )
            )

    pasos = datos.get("pasos")
    if not isinstance(pasos, list):
        return decisiones

    vio_grafico_narrado = False
    func_anterior: str | None = None
    rango_anterior: list[float] | None = None

    for idx, paso in enumerate(pasos, 1):
        if not isinstance(paso, dict):
            continue
        vis = paso.get("visual")
        voz = str(paso.get("voz") or "")
        tex = str(paso.get("tex") or "")
        nombre_escena = f"paso {idx}"

        if tex and _PATRON_NEQ_ROTO.search(tex):
            tex_arreglado = _PATRON_NEQ_ROTO.sub(r"\\neq ", tex)
            tex_arreglado = re.sub(r"\s+", " ", tex_arreglado).strip()
            decisiones.append(
                DecisionEscenaIA(
                    escena=nombre_escena,
                    accion="pasar_a_tex",
                    motivo="Comando LaTeX '\\neq' roto por salto de línea ('eq' crudo); se restaura '\\neq'.",
                    nuevo_tex=tex_arreglado,
                )
            )

        if isinstance(vis, dict) and _es_barras_relleno(vis):
            decisiones.append(
                DecisionEscenaIA(
                    escena=nombre_escena,
                    accion="quitar_visual",
                    motivo="Gráfico de barras artificial sin magnitud real; quitarlo deja lucir la tarjeta de error/corrección a tamaño completo.",
                )
            )
            continue

        if isinstance(vis, dict) and vis.get("tipo") == "grafico_funcion":
            habla_de_grafico = bool(_PISTAS_GRAFICO_EN_VOZ.search(voz)) or bool(vis.get("movimiento"))
            func_actual = str(vis.get("funcion") or "")
            rango_actual = list(vis.get("rango") or [-4.0, 4.0])

            # Si aún no se ha introducido ninguna gráfica en el relato y este paso es puro cálculo/error:
            if not habla_de_grafico and not vio_grafico_narrado and tex:
                decisiones.append(
                    DecisionEscenaIA(
                        escena=nombre_escena,
                        accion="quitar_visual",
                        motivo="Paso algebraico/aritmético donde la voz aún no nombra la gráfica; sin ella aprovecha toda la escena.",
                    )
                )
                continue

            vio_grafico_narrado = True
            # Si repite la función anterior pero el paso compara (√x)² = x con restricción x >= 0:
            sugerencia_comp = _extraer_funcion_comparada(tex, rango_anterior or rango_actual)
            if sugerencia_comp is not None and (
                func_actual != sugerencia_comp.funcion or vis.get("movimiento") != "area"
            ):
                sugerencia_comp.eje_x = str(vis.get("eje_x") or "x")
                sugerencia_comp.eje_y = str(vis.get("eje_y") or "f(x)")
                decisiones.append(
                    DecisionEscenaIA(
                        escena=nombre_escena,
                        accion="cambiar_visual",
                        motivo=(
                            "Sinergia visual: al comparar (√x)² para x ≥ 0, usa 'sqrt(x)**2' en el mismo marco "
                            "con barrido 'area' en [0, máx] y foco en (0, 0) para mostrar que x < 0 no existe."
                        ),
                        visual=sugerencia_comp,
                    )
                )
                func_anterior, rango_anterior = sugerencia_comp.funcion, list(sugerencia_comp.rango)
                continue

            # Si el relato describe pendiente/derivada pero el gráfico está quieto (sin tangente):
            if not vis.get("movimiento") and _PATRON_PENDIENTE.search(voz):
                decisiones.append(
                    DecisionEscenaIA(
                        escena=nombre_escena,
                        accion="cambiar_visual",
                        motivo="Sinergia visual: la voz habla de pendiente/derivada; activar 'movimiento: tangente' muestra la pendiente en vivo.",
                        visual=VisualSugeridoIA(
                            tipo="grafico_funcion",
                            funcion=func_actual,
                            eje_x=str(vis.get("eje_x") or "x"),
                            eje_y=str(vis.get("eje_y") or "f(x)"),
                            rango=rango_actual,
                            movimiento="tangente",
                            desde=float(rango_actual[0]),
                            hasta=float(rango_actual[1]),
                            anotar=["pendiente"],
                            enfocar=list(vis.get("enfocar") or []),
                        ),
                    )
                )
                func_anterior, rango_anterior = func_actual, rango_actual
                continue

            # Si el relato describe signos/lados/regiones pero el gráfico está quieto (sin movimiento):
            if not vis.get("movimiento") and _PATRON_TRAMOS_AREA.search(voz):
                d_ini = 0.0 if _PATRON_RESTRICCION_POSITIVA.search(voz) and rango_actual[1] > 0 else float(rango_actual[0])
                d_fin = float(rango_actual[1])
                decisiones.append(
                    DecisionEscenaIA(
                        escena=nombre_escena,
                        accion="cambiar_visual",
                        motivo="Sinergia visual: la voz describe tramos/signos; activar 'movimiento: area' pinta la región en vivo.",
                        visual=VisualSugeridoIA(
                            tipo="grafico_funcion",
                            funcion=func_actual,
                            eje_x=str(vis.get("eje_x") or "x"),
                            eje_y=str(vis.get("eje_y") or "f(x)"),
                            rango=rango_actual,
                            movimiento="area",
                            desde=d_ini,
                            hasta=d_fin,
                            enfocar=list(vis.get("enfocar") or []),
                        ),
                    )
                )
                func_anterior, rango_anterior = func_actual, rango_actual
                continue

            if (
                func_anterior is not None
                and func_actual == func_anterior
                and rango_anterior is not None
                and rango_anterior[0] < 0
                and (_PATRON_RESTRICCION_POSITIVA.search(tex) or _PATRON_RESTRICCION_POSITIVA.search(voz))
            ):
                nuevo_r = [0.0, float(rango_anterior[1])]
                decisiones.append(
                    DecisionEscenaIA(
                        escena=nombre_escena,
                        accion="cambiar_visual",
                        motivo="El paso restringe el dominio a x ≥ 0; ajustar el rango del gráfico sincroniza imagen y voz.",
                        visual=VisualSugeridoIA(
                            tipo="grafico_funcion",
                            funcion=func_actual,
                            eje_x=str(vis.get("eje_x") or "x"),
                            eje_y=str(vis.get("eje_y") or "f(x)"),
                            rango=nuevo_r,
                        ),
                    )
                )
                func_anterior, rango_anterior = func_actual, nuevo_r
                continue

            func_anterior, rango_anterior = func_actual, rango_actual
            continue

        # Sinergia determinista para Física e Ingeniería (proyectil, fuerzas, sólidos 3D, polígonos):
        if isinstance(vis, dict):
            tipo_v = str(vis.get("tipo") or "")
            anotar_act = list(vis.get("anotar") or [])
            if tipo_v == "proyectil":
                faltan = []
                if _PATRON_COMPONENTES_FIS.search(voz) and "componentes" not in anotar_act:
                    faltan.append("componentes")
                if re.search(r"\balcance\b", voz, re.I) and "alcance" not in anotar_act:
                    faltan.append("alcance")
                if re.search(r"\baltura\s+m[aá]xima\b", voz, re.I) and "altura_maxima" not in anotar_act:
                    faltan.append("altura_maxima")
                if faltan and len(anotar_act) < 2:
                    nuevas_marcas = (anotar_act + faltan)[:2]
                    decisiones.append(
                        DecisionEscenaIA(
                            escena=nombre_escena,
                            accion="cambiar_visual",
                            motivo=f"Sinergia física: la voz nombra {faltan[0]}; activar 'anotar: {nuevas_marcas}' en el proyectil.",
                            visual=VisualSugeridoIA(tipo="proyectil", anotar=nuevas_marcas),
                        )
                    )
            elif tipo_v == "diagrama_fuerzas" and vis.get("angulo") is not None and not vis.get("descomponer"):
                if _PATRON_COMPONENTES_FIS.search(voz):
                    decisiones.append(
                        DecisionEscenaIA(
                            escena=nombre_escena,
                            accion="cambiar_visual",
                            motivo="Sinergia física: plano inclinado con componentes/seno/coseno en la voz; activa 'descomponer: true'.",
                            visual=VisualSugeridoIA(tipo="diagrama_fuerzas", descomponer=True),
                        )
                    )
            elif tipo_v in ("solido_3d", "solido", "poligono_regular"):
                faltan_geo = []
                if tipo_v != "poligono_regular" and re.search(r"\bvolumen\b", voz, re.I) and "volumen" not in anotar_act:
                    faltan_geo.append("volumen")
                if re.search(r"\b[aá]rea\b", voz, re.I) and "area" not in anotar_act:
                    faltan_geo.append("area")
                if faltan_geo and len(anotar_act) < 2:
                    nuevas_marcas = (anotar_act + faltan_geo)[:2]
                    decisiones.append(
                        DecisionEscenaIA(
                            escena=nombre_escena,
                            accion="cambiar_visual",
                            motivo=f"Sinergia geométrica: la voz nombra {faltan_geo[0]}; activa 'anotar: {nuevas_marcas}'.",
                            visual=VisualSugeridoIA(tipo=tipo_v, anotar=nuevas_marcas),
                        )
                    )

    return decisiones


def _carpeta_salida_de_guion(ruta_guion: Path) -> Path:
    from .render import slug

    return raiz_proyecto() / "salida" / slug(ruta_guion.stem)


def extraer_cuadros_por_escena(carpeta_salida: Path) -> list[tuple[str, bytes]]:
    """Extrae 1 cuadro JPEG real por escena usando ``linea_de_tiempo.json`` y el MP4 renderizado.

    Muestrea en ``inicio + duracion * 0.55`` para capturar la escena completa tras sus transiciones.
    """
    import json
    import subprocess
    import tempfile

    linea_path = carpeta_salida / "linea_de_tiempo.json"
    if not linea_path.exists():
        return []
    mp4 = carpeta_salida / f"{carpeta_salida.name}.mp4"
    if not mp4.exists():
        cands = sorted(carpeta_salida.glob("*.mp4"))
        if not cands:
            return []
        mp4 = cands[0]
    try:
        linea = json.loads(linea_path.read_text(encoding="utf-8"))
    except Exception:
        return []
    bloques = linea.get("bloques") if isinstance(linea, dict) else None
    if not isinstance(bloques, list) or not bloques:
        return []

    cuadros: list[tuple[str, bytes]] = []
    with tempfile.TemporaryDirectory() as tmp:
        for idx, b in enumerate(bloques):
            if not isinstance(b, dict):
                continue
            sec = str(b.get("seccion") or f"bloque_{idx + 1}")
            inicio = float(b.get("inicio") or 0.0)
            dur = float(b.get("duracion") or 0.0)
            t = round(inicio + max(0.3, dur * 0.55), 2)
            out = Path(tmp) / f"escena_{idx:02d}.jpg"
            proc = subprocess.run(
                ["ffmpeg", "-y", "-v", "error", "-ss", str(t), "-i", str(mp4), "-vframes", "1", "-q:v", "3", str(out)],
                capture_output=True,
                check=False,
            )
            if proc.returncode == 0 and out.exists():
                cuadros.append((f"{sec} @ {t:.1f}s", out.read_bytes()))
    return cuadros


def analizar_espacio_render(
    carpeta_salida: Path, *, cuadros_escena: list[tuple[str, bytes]] | None = None
) -> list[str]:
    """Inspecciona los cuadros reales de cada escena (si existen) o las celdas de ``hoja-contactos.jpg``."""
    import tempfile

    alertas: list[str] = []
    if cuadros_escena is None:
        cuadros_escena = extraer_cuadros_por_escena(carpeta_salida)
    if cuadros_escena:
        with tempfile.TemporaryDirectory() as tmp:
            for idx, (etiqueta, data) in enumerate(cuadros_escena):
                sec_nombre = etiqueta.split("@")[0].strip().lower()
                if sec_nombre in ("gancho", "cierre", "llamado"):
                    continue
                p_cuadro = Path(tmp) / f"esc_{idx}.jpg"
                p_cuadro.write_bytes(data)
                m = medir_ocupacion_cuadro(p_cuadro)
                if m.desaprovechado:
                    alertas.append(f"Escena '{etiqueta}': {m.detalle}")
        return alertas

    hoja = carpeta_salida / "hoja-contactos.jpg"
    if not hoja.exists():
        return []
    im = Image.open(hoja).convert("RGB")
    w, h = im.size
    cols, filas = 3, 3
    cw, ch = w // cols, h // filas
    with tempfile.TemporaryDirectory() as tmp:
        # Omitimos la celda 0 (entrada gancho) y la 8 (cierre de marca) porque son portadas/cierres limpios.
        for idx in range(1, cols * filas - 1):
            f, c_idx = divmod(idx, cols)
            recorte = im.crop((c_idx * cw + 8, f * ch + 8, (c_idx + 1) * cw - 8, (f + 1) * ch - 8))
            p_celda = Path(tmp) / f"celda_{idx}.jpg"
            recorte.save(p_celda, quality=90)
            m = medir_ocupacion_cuadro(p_celda)
            if m.desaprovechado:
                alertas.append(f"Cuadro {idx + 1}/9 de hoja de contactos: {m.detalle}")
    return alertas


def _visual_a_dict(v: VisualSugeridoIA, previo: dict[str, Any] | None = None) -> dict[str, Any]:
    d: dict[str, Any] = dict(previo) if isinstance(previo, dict) and previo.get("tipo") == v.tipo else {"tipo": v.tipo}
    if v.tipo == "grafico_funcion":
        d["funcion"] = v.funcion or d.get("funcion") or "x"
        d["eje_x"] = v.eje_x or d.get("eje_x") or "x"
        d["eje_y"] = v.eje_y or d.get("eje_y") or "f(x)"
        d["rango"] = v.rango if len(v.rango) == 2 and v.rango[0] < v.rango[1] else list(d.get("rango") or [-4.0, 4.0])
        if v.movimiento:
            d["movimiento"] = v.movimiento
        if v.desde is not None:
            d["desde"] = v.desde
        if v.hasta is not None:
            d["hasta"] = v.hasta
        if len(v.enfocar) == 2:
            d["enfocar"] = [float(v.enfocar[0]), float(v.enfocar[1])]
        if len(v.hueco) == 2:
            d["hueco"] = [float(v.hueco[0]), float(v.hueco[1])]
    if v.descomponer is not None:
        d["descomponer"] = bool(v.descomponer)
    if v.anotar:
        d["anotar"] = list(v.anotar)
    if v.tipo == "clip_3d":
        if v.escena_3d:
            d["escena_3d"] = v.escena_3d
        if v.modelo_glb:
            d["modelo_glb"] = v.modelo_glb
    if v.capas_animadas and v.tipo in ("ilustracion", "clip_3d"):
        capas_out: list[dict[str, Any]] = []
        for c_ia in v.capas_animadas:
            item: dict[str, Any] = {"tipo": c_ia.tipo}
            if c_ia.tipo in ("flujo", "trayectoria") and len(c_ia.puntos) >= 2:
                item["puntos"] = [[round(float(x), 3), round(float(y), 3)] for x, y in c_ia.puntos]
            elif c_ia.tipo == "flecha" and len(c_ia.desde) == 2 and len(c_ia.hasta) == 2:
                item["desde"] = [round(float(c_ia.desde[0]), 3), round(float(c_ia.desde[1]), 3)]
                item["hasta"] = [round(float(c_ia.hasta[0]), 3), round(float(c_ia.hasta[1]), 3)]
            elif c_ia.tipo == "rebalse":
                if len(c_ia.centro) == 2:
                    item["centro"] = [round(float(c_ia.centro[0]), 3), round(float(c_ia.centro[1]), 3)]
                elif len(c_ia.zona) == 4:
                    item["zona"] = [round(float(z), 3) for z in c_ia.zona]
                else:
                    continue
            elif c_ia.tipo == "foco" and len(c_ia.centro) == 2:
                item["centro"] = [round(float(c_ia.centro[0]), 3), round(float(c_ia.centro[1]), 3)]
            else:
                continue
            if c_ia.color:
                item["color"] = c_ia.color
            if c_ia.etiqueta:
                item["etiqueta"] = c_ia.etiqueta
            if c_ia.velocidad and c_ia.velocidad != 1.0:
                item["velocidad"] = float(c_ia.velocidad)
            capas_out.append(item)
        if capas_out:
            d["capas_animadas"] = capas_out
    return d


def aplicar_decisiones_en_dict(datos: dict[str, Any], decisiones: list[DecisionEscenaIA]) -> int:
    """Aplica las decisiones accionables sobre una copia/estructura YAML en memoria y devuelve cuántos cambios hizo."""
    cambios = 0
    pasos = datos.get("pasos") if isinstance(datos.get("pasos"), list) else []

    for dec in decisiones:
        esc = dec.escena.strip().lower()
        blanco: dict[str, Any] | None = None
        if esc == "gancho" and isinstance(datos.get("gancho"), dict):
            blanco = datos["gancho"]
        elif esc == "enunciado" and isinstance(datos.get("enunciado"), dict):
            blanco = datos["enunciado"]
        elif esc.startswith("paso "):
            m = re.match(r"paso\s+(\d+)", esc)
            if m:
                idx = int(m.group(1)) - 1
                if 0 <= idx < len(pasos) and isinstance(pasos[idx], dict):
                    blanco = pasos[idx]
        if blanco is None:
            continue

        if dec.accion == "quitar_visual" and "visual" in blanco:
            blanco.pop("visual", None)
            cambios += 1
        elif dec.accion in ("poner_visual", "cambiar_visual") and dec.visual is not None:
            nuevo_vis = _visual_a_dict(dec.visual, previo=blanco.get("visual"))
            if blanco.get("visual") != nuevo_vis:
                blanco["visual"] = nuevo_vis
                cambios += 1
        elif dec.accion == "pasar_a_tex" and dec.nuevo_tex.strip():
            tex_limpio = dec.nuevo_tex.strip().strip("$").strip()
            blanco["tex"] = tex_limpio
            if dec.nuevo_texto.strip():
                blanco["texto"] = dec.nuevo_texto.strip()
            cambios += 1
    return cambios


def aplicar_decisiones(ruta_guion: Path, decisiones: list[DecisionEscenaIA]) -> int:
    """Aplica las decisiones al archivo YAML validando que el resultado siga siendo un ``Guion`` válido."""
    import copy

    original = yaml.safe_load(ruta_guion.read_text(encoding="utf-8"))
    if not isinstance(original, dict):
        return 0
    candidato = copy.deepcopy(original)
    cambios = aplicar_decisiones_en_dict(candidato, decisiones)
    if cambios == 0:
        return 0
    # Garantía de integridad: nunca escribir un YAML que el motor no pueda cargar.
    Guion.model_validate(candidato)
    texto_yaml = yaml.safe_dump(candidato, allow_unicode=True, sort_keys=False, width=110)
    escribir_atomico(ruta_guion, texto_yaml)
    return cambios


def asesorar_guion(
    ruta_guion: Path,
    *,
    usar_ia: bool = True,
    modelo: str = ia.MODELO_POR_DEFECTO,
    cliente: Any = None,
    avisar: Callable[..., None] | None = None,
) -> ResultadoAsesorVisual:
    """Ejecuta el Asesor Visual sobre un guion YAML (y su hoja de contactos renderizada si existe)."""
    ruta_guion = Path(ruta_guion).expanduser().resolve()
    texto_yaml = ruta_guion.read_text(encoding="utf-8")
    datos = yaml.safe_load(texto_yaml)
    if not isinstance(datos, dict):
        raise ValueError(f"El archivo {ruta_guion} no contiene un guion YAML válido.")

    decisiones_locales = depurar_visuales_por_relato(datos)
    carpeta_salida = _carpeta_salida_de_guion(ruta_guion)
    cuadros_escena = extraer_cuadros_por_escena(carpeta_salida)
    alertas_espacio = analizar_espacio_render(carpeta_salida, cuadros_escena=cuadros_escena)
    try:
        from .asesor_gancho import nota_gancho_rapida
        from .guion import cargar_guion

        for obs in nota_gancho_rapida(cargar_guion(ruta_guion)):
            alertas_espacio.append(f"[Gancho 0-3s] {obs}")
    except Exception:
        pass

    if not usar_ia:
        penalizacion = 12 * len(decisiones_locales) + 10 * len(alertas_espacio)
        puntaje = max(40, 100 - penalizacion)
        resumen = (
            "Guion visualmente sincronizado con el relato y con buen aprovechamiento de escena."
            if not decisiones_locales and not alertas_espacio
            else f"Se detectaron {len(decisiones_locales)} ajuste(s) de sincronización/LaTeX y {len(alertas_espacio)} alerta(s) de espacio."
        )
        espacio_txt = (
            "Sin escenas desaprovechadas en la hoja de contactos."
            if not alertas_espacio
            else " · ".join(alertas_espacio)
        )
        return ResultadoAsesorVisual(
            ruta_guion=ruta_guion,
            usado_ia=False,
            modelo="local",
            puntaje_visual=puntaje,
            resumen=resumen,
            aprovechamiento_espacio=espacio_txt,
            decisiones=decisiones_locales,
            alertas_espacio=alertas_espacio,
        )

    from google.genai import types
    from .redactor import pedir_json

    conexion = cliente or ia.cliente()
    pistas_previas = ""
    if decisiones_locales or alertas_espacio:
        lineas_pistas = [f"- [{d.escena}] {d.accion}: {d.motivo}" for d in decisiones_locales]
        lineas_pistas += [f"- [espacio] {a}" for a in alertas_espacio]
        pistas_previas = "\n\nPRE-DIAGNÓSTICO AUTOMÁTICO DEL MOTOR:\n" + "\n".join(lineas_pistas)

    contenido: list[Any] = [
        f"GUION YAML ({ruta_guion.name}):\n```yaml\n{texto_yaml}\n```{pistas_previas}"
    ]
    # Adjunta ilustraciones originales del guion para que Gemini Vision ubique coordenadas [0..1] exactas.
    imagenes_vistas: set[str] = set()
    bloques_con_visual: list[tuple[str, Any]] = [
        ("gancho", datos.get("gancho") or {}),
        ("enunciado", datos.get("enunciado") or {}),
        *[(f"paso {i}", p) for i, p in enumerate(datos.get("pasos") or [], start=1) if isinstance(p, dict)],
    ]
    for etq_b, blq in bloques_con_visual:
        vis = blq.get("visual") if isinstance(blq, dict) else getattr(blq, "visual", None)
        ruta_img_str = (vis.get("imagen") if isinstance(vis, dict) else getattr(vis, "imagen", None)) if vis else None
        if not ruta_img_str or ruta_img_str in imagenes_vistas:
            continue
        p_img = Path(str(ruta_img_str))
        if not p_img.is_absolute():
            p_img = raiz_proyecto() / p_img
        if p_img.exists() and p_img.suffix.lower() in (".jpg", ".jpeg", ".png", ".webp"):
            imagenes_vistas.add(ruta_img_str)
            mime = "image/png" if p_img.suffix.lower() == ".png" else "image/jpeg"
            contenido.append(f"[Ilustración original de {etq_b}: {ruta_img_str}]")
            contenido.append(types.Part.from_bytes(data=p_img.read_bytes(), mime_type=mime))
    if cuadros_escena:
        contenido.append(
            f"Adjunto {len(cuadros_escena)} cuadros reales extraídos de cada bloque de linea_de_tiempo.json "
            "para que evalúes escena por escena la sinergia visual y el aprovechamiento del espacio 9:16:"
        )
        for etiqueta, data in cuadros_escena:
            contenido.append(f"[Escena: {etiqueta}]")
            contenido.append(types.Part.from_bytes(data=data, mime_type="image/jpeg"))
    else:
        hoja = carpeta_salida / "hoja-contactos.jpg"
        if hoja.exists():
            contenido.append(
                "Adjunto la hoja-contactos.jpg (grilla 3×3 en orden de lectura) del último render para que evalúes "
                "el aprovechamiento real del espacio por escena:"
            )
            contenido.append(types.Part.from_bytes(data=hoja.read_bytes(), mime_type="image/jpeg"))

    modelo_efectivo = modelo

    def _avisar_cambio(msg: str, nuevo_modelo: str) -> None:
        nonlocal modelo_efectivo
        modelo_efectivo = nuevo_modelo
        if avisar is not None:
            avisar(msg, nuevo_modelo)

    informe: InformeAsesorIA = pedir_json(
        conexion,
        modelo,
        _plantilla_asesor(),
        contenido,
        InformeAsesorIA,
        "low",
        avisar=_avisar_cambio,
    )
    decisiones_utiles = [d for d in informe.decisiones if d.accion != "mantener"]
    return ResultadoAsesorVisual(
        ruta_guion=ruta_guion,
        usado_ia=True,
        modelo=modelo_efectivo,
        puntaje_visual=informe.puntaje_visual,
        resumen=informe.resumen,
        aprovechamiento_espacio=informe.aprovechamiento_espacio,
        decisiones=decisiones_utiles,
        alertas_espacio=alertas_espacio,
    )
