"""Una pareja: el mismo contenido en dos formas, una para Instagram y una para TikTok.

La decisión se toma en tres pasos para no pedirle seis guiones completos a la IA de una vez:

1. Un cazador de formas propone DOS moldes posibles, con evidencia y gancho para cada red.
2. Un experto senior elige uno, deja confianza, alternativa, riesgo y alerta.
3. Dos llamadas escriben los guiones: Instagram explicativo y TikTok de impacto.

El experto mira el rastro de moldes recientes (``mis_ajustes/historial_moldes.json`` y los videos
ya salidos) para no repetir la misma forma sin darse cuenta. No bloquea: si repetir es la única
forma honesta, elige y lo advierte. El tema de Instagram sale del molde; TikTok va sobre la pizarra
clara con el color de la serie heredado. La pareja comparte idea y color, no render: son dos videos.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable, Literal

from pydantic import BaseModel, Field

from . import ia
from .conductas import avisos_de_conducta, pista_de_conducta
from .errores import ErrorMotor
from .historial_moldes import Rastro, huella_contenido, leer_rastro
from .moldes import MOLDES, moldes_para_ia, normalizar_molde, opciones_de_moldes
from .pilares import parametros_de_guion, plan_de_pilar

Molde = Literal["pov", "tres_errores", "mito_realidad", "nadie_te_enseno", "reto", "dato_nocturno"]
MOLDES_VALIDOS = tuple(MOLDES)

SISTEMA_CAZADOR = f"""Eres cazador de formas de Tu Profe Industrial, un canal de matemática, física
e ingeniería para estudiantes chilenos. Recibes un contenido y propones exactamente DOS moldes
distintos que podrían sostenerlo. No escribes el guion.

Los moldes disponibles son:
{moldes_para_ia()}

Para cada candidato entrega:
- evidencia: la frase, el dato o la estructura del contenido que justifica ese molde. Si no hay
  evidencia suficiente, dilo; no la inventes.
- gancho_ig: qué promete el video en Instagram (entender, guardar para el examen, corregir un error).
- gancho_tt: la tensión del primer segundo en TikTok, sin contexto previo.
- riesgo: qué podría sonar forzado, repetido o poco creíble.

Piensa en las dos redes desde el principio: Instagram premia claridad y guardado; TikTok premia
tensión y retención. No propongas dos variantes del mismo molde. No inventes datos, cifras,
fórmulas, autoridades ni precios. Devuelve SOLO el JSON del esquema."""

SISTEMA_EXPERTO = """Eres editor senior de contenido educativo para Instagram y TikTok. Llevas años
convirtiendo clases en series que se entienden y se recuerdan. No eliges el molde que más te gusta:
eliges el que el contenido puede sostener de verdad en las dos redes.

Recibes dos candidatos con evidencia, ganchos y riesgos, el contenido original y el rastro de lo
que ya se publicó. Evalúa con rigor:
1. Estructura real: ¿el contenido ya trae tres errores, un mito, un paso a paso, un reto o un dato
   que contradice la intuición? El molde debe salir del contenido, no de una plantilla.
2. Dos redes: Instagram necesita claridad y una razón para guardar; TikTok necesita tensión en el
   primer segundo. Si un candidato solo funciona en una red, dilo en el riesgo.
3. Rastro: repetir un molde reciente se penaliza. Si el contenido solo calza con uno repetido,
   elígelo, dilo en la alerta y baja la confianza; no lo escondas.
4. Contenido ya hecho: si el mismo contenido ya produjo una pareja, no lo bloquees. Busca un ángulo
   distinto o mejor y adviértelo.
5. Rigor: no inventes datos. Si falta información para sostener el molde, baja la confianza.

Confianza: 85-100 el contenido sostiene el molde con claridad; 70-84 lo sostiene con un ajuste;
50-69 depende de supuestos; 0-49 es forzado o el contenido no alcanza.

Devuelve el molde elegido, materia, nivel, un título corto sin fórmulas, la idea central en una
frase, por_que, confianza, alternativa, por_que_alternativa, gancho_ig, gancho_tt, riesgo y alerta.
Devuelve SOLO el JSON del esquema."""

SISTEMA_EXPERTO_FORZADO = """Eres editor senior de contenido educativo para Instagram y TikTok.
La persona ya eligió el molde: no lo cambies. Complétalo con materia, nivel, un título corto sin
fórmulas, la idea central en una frase, por_que, confianza, gancho_ig, gancho_tt, riesgo y alerta.
Si el molde no calza con el contenido, dilo en la alerta y baja la confianza, pero respétalo. No
inventes datos. Devuelve SOLO el JSON del esquema."""


class CandidatoMolde(BaseModel):
    """Una forma posible, con la evidencia que la sostiene y el gancho de cada red."""

    molde: Molde
    evidencia: str = Field(description="Frase o dato del contenido que justifica este molde")
    gancho_ig: str = Field(default="", description="Promesa para Instagram: entender o guardar")
    gancho_tt: str = Field(default="", description="Tensión del primer segundo en TikTok")
    riesgo: str = Field(default="", description="Qué podría sonar forzado o repetido")


class PropuestaMoldes(BaseModel):
    """Lo que devuelve el cazador antes de que decida el experto."""

    candidatos: list[CandidatoMolde] = Field(min_length=2, max_length=2)
    materia: Literal["matematica", "fisica", "ingenieria"]
    nivel: str
    titulo: str
    idea_central: str


class FormaPareja(BaseModel):
    """La decisión final: molde, metadatos y la auditoría de por qué se eligió."""

    molde: Molde
    materia: Literal["matematica", "fisica", "ingenieria"]
    nivel: str = Field(description="Nivel de los estudiantes, ej. «3° medio»")
    titulo: str = Field(description="Título corto, sin fórmulas, que se pueda leer en un celular")
    idea_central: str = Field(description="La UNA idea que el estudiante se lleva, en una frase")
    por_que: str = Field(default="", description="Por qué este molde le sirve al contenido")
    confianza: int = Field(default=0, ge=0, le=100, description="Confianza del experto, 0 a 100")
    alternativa: str = Field(default="", description="El molde que quedó segundo")
    por_que_alternativa: str = Field(default="", description="Por qué no se eligió el segundo")
    gancho_ig: str = Field(default="", description="Promesa del video en Instagram")
    gancho_tt: str = Field(default="", description="Tensión del primer segundo en TikTok")
    riesgo: str = Field(default="", description="Riesgo editorial del molde elegido")
    alerta: str = Field(default="", description="Advertencia para revisar antes de publicar")
    forzado: bool = Field(default=False, description="La persona eligió el molde a mano")
    repite_contenido: bool = Field(default=False, description="Ya existe una pareja de este contenido")
    candidatos: list[Molde] = Field(default_factory=list, description="Los dos moldes que compitieron")


@dataclass(frozen=True)
class Mitad:
    red: Literal["instagram", "tiktok"]
    tema: str
    portada_estilo: str


@dataclass(frozen=True)
class PlanPareja:
    molde: str
    familia: str
    ig: Mitad
    tiktok: Mitad
    pilar: str = ""


@dataclass
class ResultadoPareja:
    forma: FormaPareja
    plan: PlanPareja
    guiones: list[Any] = field(default_factory=list)
    videos: list[Any] = field(default_factory=list)
    # Lo que la guarda vio en cada guion nuevo: una línea visible por red. No bloquea ni reescribe.
    avisos: list[str] = field(default_factory=list)
    # Una línea por parámetro aplicado a las dos mitades: de qué pilar salió y qué se sobrescribió.
    parametros: list[str] = field(default_factory=list)


def _parametros_de_pieza(
    molde: str, red: str, manuales: dict[str, Any], pilar_id: str
) -> dict[str, tuple[Any, str]]:
    """Primero lo que declaró el pilar; encima, lo que pidió la persona, cada valor validado.

    El origen va en el propio dato para que la traza del guion diga «del pilar verde» o «a mano; el
    pilar verde pedía 5». No se ejecuta nada: se escribe el campo del guion y queda a la vista.
    """
    salida = dict(parametros_de_guion(molde, red))
    for clave, valor in manuales.items():
        valor = _valor_del_guion(clave, valor)
        if clave == "zoom_continuo" and (red != "tiktok" or pilar_id != "azul"):
            if valor:
                raise ErrorMotor(
                    "El zoom continuo está reservado a la Pareja 6 de TikTok.",
                    ayuda="Decláralo solo en el guion azul de TikTok, no como parámetro de ambas redes.",
                )
            continue
        pedido = salida.get(clave)
        origen = "a mano" if pedido is None else f"a mano; el pilar {pilar_id} pedía {pedido[0]}"
        salida[clave] = (valor, origen)
    return salida


def _valor_del_guion(clave: str, valor: Any) -> Any:
    """Chequea el valor contra el campo real del guion antes de escribir nada."""
    from typing import Annotated

    from pydantic import TypeAdapter, ValidationError

    from .guion import Guion

    campo = Guion.model_fields.get(clave)
    if campo is None:
        raise ErrorMotor(
            f"«{clave}» no es un parámetro del guion.",
            ayuda="Los que se pueden pedir a mano: cuenta_atras, zoom_continuo, publicar_a_las, camara.",
        )
    tipo = campo.annotation if not campo.metadata else Annotated[campo.annotation, *campo.metadata]
    try:
        return TypeAdapter(tipo).validate_python(valor)
    except (ValidationError, TypeError) as error:
        raise ErrorMotor(
            f"«{valor}» no sirve para {clave}.",
            ayuda="Cuenta atrás: 1 a 60 segundos. Zoom: true/false. Hora: «21:00». Cámara: quieta/suave/fuerte.",
        ) from error


def _parametros_por_red(parametros: dict[str, Any] | None) -> dict[str, dict[str, Any]]:
    """``{"tiktok": {"cuenta_atras": 5}}``, ``{"ig": {...}}`` o claves sueltas = para las dos mitades."""
    por_red: dict[str, dict[str, Any]] = {"instagram": {}, "tiktok": {}}
    for clave, valor in (parametros or {}).items():
        red = {"ig": "instagram", "instagram": "instagram", "tt": "tiktok", "tiktok": "tiktok"}.get(clave)
        if red is None:
            por_red["instagram"][clave] = valor
            por_red["tiktok"][clave] = valor
            continue
        if not isinstance(valor, dict):
            raise ErrorMotor(
                f"Los parámetros de {red} van como pares «{red}.cuenta_atras=5».",
                ayuda="Se pasan con --parametro o como dict por JSON.",
            )
        por_red[red].update(valor)
    return por_red


def plan_de_pareja(molde: str) -> PlanPareja:
    """La pareja por defecto: Instagram con el tema del molde y TikTok en pizarra clara.

    La decisión viene de la capa de pilares (``plantillas/pilares.yaml``): el pilar que sostiene el
    molde aporta el color de la serie y el acento de TikTok. Instagram usa el tema del molde; TikTok
    mantiene la pizarra acrílica y toma el color del pilar. Así las dos mitades se reconocen como la
    misma idea.
    """
    clave = normalizar_molde(molde)
    if not clave:
        raise ErrorMotor(
            f"El molde «{molde}» no existe.",
            ayuda=f"Opciones: {opciones_de_moldes()}.",
        )
    plan = plan_de_pilar(clave)
    return PlanPareja(
        molde=clave,
        familia=plan.familia,
        ig=Mitad(red="instagram", tema=plan.tema_ig, portada_estilo=plan.familia),
        tiktok=Mitad(red="tiktok", tema=plan.tema_tiktok, portada_estilo=plan.familia),
        pilar=plan.pilar,
    )


def _contexto_rastro(rastro: Rastro, repite: bool) -> str:
    """Lo que el experto debe ver para no repetir sin darse cuenta."""
    lineas = []
    if rastro.moldes:
        lineas.append("Moldes recientes (del más nuevo al más viejo): " + ", ".join(rastro.moldes) + ".")
    if rastro.titulos:
        lineas.append("Títulos recientes: " + "; ".join(rastro.titulos) + ".")
    lineas.append(f"Este mismo contenido ya se usó: {'sí' if repite else 'no'}.")
    return " ".join(lineas)


def _brief_candidatos(propuesta: PropuestaMoldes) -> str:
    """Los dos candidatos, con evidencia y ganchos, para que el experto decida con la vista puesta."""
    lineas = ["CANDIDATOS DEL CAZADOR (elige uno):"]
    for numero, candidato in enumerate(propuesta.candidatos, start=1):
        lineas.append(
            f"{numero}. {candidato.molde}. Evidencia: {candidato.evidencia} "
            f"Gancho Instagram: {candidato.gancho_ig} "
            f"Gancho TikTok: {candidato.gancho_tt} "
            f"Riesgo: {candidato.riesgo}"
        )
    return "\n".join(lineas)


def _titulo_de_respaldo(contenido: str) -> str:
    texto = " ".join(contenido.split())
    return texto[:70].rstrip(" ,.;:") or "Contenido sin título"


def _respaldo(propuesta: PropuestaMoldes, *, repite: bool, motivo: str) -> FormaPareja:
    """Si el experto falla, no se pierde la pareja: se usa el primer candidato y se avisa."""
    primero, segundo = propuesta.candidatos
    return FormaPareja(
        molde=primero.molde,
        materia=propuesta.materia,
        nivel=propuesta.nivel,
        titulo=propuesta.titulo,
        idea_central=propuesta.idea_central,
        por_que="El experto no respondió; se usó el primer candidato del cazador.",
        confianza=0,
        alternativa=segundo.molde,
        por_que_alternativa="Sin segunda opinión.",
        gancho_ig=primero.gancho_ig,
        gancho_tt=primero.gancho_tt,
        riesgo=primero.riesgo,
        alerta=f"{motivo} No hubo segunda opinión: se usó el primer candidato; revisa el molde y la idea central antes de publicar.",
        repite_contenido=repite,
        candidatos=[primero.molde, segundo.molde],
    )


def clasificar_contenido(
    contenido: str,
    *,
    materia: str | None = None,
    nivel: str | None = None,
    modelo: str = ia.MODELO_POR_DEFECTO,
    molde_forzado: str | None = None,
    rastro: Rastro | None = None,
    cliente: Any | None = None,
    pedir_json_fn: Callable[..., Any] | None = None,
    avisar: Callable[..., None] = lambda *_args, **_kwargs: None,
) -> FormaPareja:
    """Dos opiniones antes de escribir: el cazador propone dos formas y el experto elige una.

    El rastro de moldes recientes entra en las dos llamadas. Si el experto falla, se usa el primer
    candidato con confianza 0 y una alerta; no se pierde la pareja. Si la persona fuerza un molde,
    se salta al cazador y el experto solo completa los metadatos.
    """
    from .redactor import leer_entrada, pedir_json

    pedir = pedir_json_fn or pedir_json
    cliente_ia = cliente or ia.cliente()
    rastro = rastro or leer_rastro()
    repite = rastro.ya_hecho(huella_contenido(contenido))
    entrada = leer_entrada(contenido)  # si es una foto o un PDF, la IA también lo ve

    pistas = []
    if materia:
        pistas.append(f"Materia: {materia}.")
    pistas.append(f"Nivel: {nivel or 'enseñanza media (Chile)'}.")
    base = [*entrada.partes(), " ".join(pistas), _contexto_rastro(rastro, repite)]

    claves: list[str] = []
    if molde_forzado:
        clave = normalizar_molde(molde_forzado)
        if not clave:
            raise ErrorMotor(
                f"El molde «{molde_forzado}» no existe.",
                ayuda=f"Opciones: {opciones_de_moldes()}.",
            )
        claves = [clave]
        brief = [
            *base,
            f"MOLDE FORZADO POR LA PERSONA: {clave}. No lo cambies.",
            "Completa materia, nivel, título, idea central, ganchos, riesgo y confianza.",
        ]
        try:
            forma = pedir(
                cliente_ia,
                modelo,
                SISTEMA_EXPERTO_FORZADO,
                brief,
                FormaPareja,
                "high",
                avisar=avisar,
            )
        except ErrorMotor:
            texto = _titulo_de_respaldo(contenido)
            forma = FormaPareja(
                molde=clave,
                materia=materia or "matematica",
                nivel=nivel or "enseñanza media",
                titulo=texto,
                idea_central=texto,
                por_que="Molde elegido por la persona; el experto no respondió.",
                confianza=0,
                alerta="El experto no respondió; revisa materia, nivel e idea central.",
            )
        forma = forma.model_copy(
            update={"molde": clave, "forzado": True, "candidatos": [clave], "repite_contenido": repite}
        )
    else:
        propuesta = pedir(
            cliente_ia,
            modelo,
            SISTEMA_CAZADOR,
            base,
            PropuestaMoldes,
            "high",
            avisar=avisar,
        )
        claves = [candidato.molde for candidato in propuesta.candidatos]
        if len(set(claves)) != 2:
            raise ErrorMotor(
                "El cazador propuso dos veces el mismo molde.",
                ayuda="Vuelve a correr la pareja o elige un molde a mano con --molde.",
            )
        try:
            forma = pedir(
                cliente_ia,
                modelo,
                SISTEMA_EXPERTO,
                [*base, _brief_candidatos(propuesta)],
                FormaPareja,
                "high",
                avisar=avisar,
            )
        except ErrorMotor as error:
            forma = _respaldo(propuesta, repite=repite, motivo=f"El experto falló ({error}).")
        else:
            if forma.molde not in claves:
                forma = _respaldo(
                    propuesta,
                    repite=repite,
                    motivo=f"El experto eligió «{forma.molde}», que no estaba entre los candidatos.",
                )
            else:
                forma = forma.model_copy(update={"candidatos": claves})

    alertas = []
    if forma.alerta.strip():
        alertas.append(forma.alerta.strip())
    if repite:
        alertas.append(
            "Ya existe una pareja con este mismo contenido; revisa que el ángulo no repita el video anterior."
        )
    if forma.confianza < 70:
        alertas.append("Confianza baja: revisa el molde y la idea central antes de publicar.")

    return forma.model_copy(
        update={
            "materia": materia or forma.materia,
            "nivel": nivel or forma.nivel,
            "forzado": bool(molde_forzado),
            "repite_contenido": repite,
            "candidatos": claves,
            "alerta": " ".join(alertas),
        }
    )


def _pistas_instagram(forma: FormaPareja) -> list[str]:
    return [
        "VERSIÓN INSTAGRAM: mismo contenido que la versión TikTok, pero contado para guardar y estudiar.",
        "Ordena el desarrollo paso a paso, con tono calmado y sin urgencia. Explica cada reemplazo.",
        f"La idea central que debe quedar es: «{forma.idea_central}». No la cambies.",
        "Cierra invitando a guardar el video para el examen, sin pedir comentarios ni seguidores.",
    ]


def _pistas_tiktok(forma: FormaPareja) -> list[str]:
    return [
        "VERSIÓN TIKTOK: mismo contenido que la versión Instagram, pero contado para retener.",
        "Abre con el dato o la pregunta de impacto en el primer segundo; no gastes el gancho en contexto.",
        "Ritmo ágil, frases cortas y solo los pasos necesarios. El desarrollo completo queda en el otro video.",
        f"La idea central que debe quedar es: «{forma.idea_central}». No la cambies.",
        "Cierra con una pregunta o un reto; en la voz no pidas comentar, seguir ni compartir.",
    ]


def producir_pareja(
    contenido: str,
    *,
    materia: str | None = None,
    nivel: str | None = None,
    modelo: str = ia.MODELO_POR_DEFECTO,
    nombre: str | None = None,
    render: bool = True,
    forzar: bool = False,
    molde_forzado: str | None = None,
    parametros: dict[str, Any] | None = None,
    registrar: Callable[..., Any] | None = None,
    avisar: Callable[..., None] = lambda *_args, **_kwargs: None,
    clasificar: Callable[..., FormaPareja] = clasificar_contenido,
    redactar_fn: Callable[..., Any] | None = None,
    crear_video_fn: Callable[..., Any] | None = None,
) -> ResultadoPareja:
    """De un contenido, dos guiones y —si ``render``— dos videos.

    Por defecto son dos videos: Instagram y TikTok. No se piden seis guiones de una vez porque el
    llamado se corta y una mitad mala arrastra a la otra. ``registrar`` deja el rastro de moldes
    después de escribir los dos guiones, haya render o no. Al final, la guarda de conducta del pilar
    agrega avisos visibles por red: no bloquea, no reescribe el guion y no toca el render.
    """
    if redactar_fn is None:
        from .redactor import redactar as redactar_fn
    if render and crear_video_fn is None:
        from .render import crear_video as crear_video_fn

    forma = clasificar(
        contenido,
        materia=materia,
        nivel=nivel,
        modelo=modelo,
        molde_forzado=molde_forzado,
        avisar=avisar,
    )
    if materia:  # lo que pide la persona manda sobre lo que deduce la IA
        forma = forma.model_copy(update={"materia": materia})
    if nivel:
        forma = forma.model_copy(update={"nivel": nivel})
    plan = plan_de_pareja(forma.molde)
    base = (nombre or forma.titulo).strip() or "pareja"
    pista_ig = pista_de_conducta(plan.pilar, "instagram")
    pista_tt = pista_de_conducta(plan.pilar, "tiktok")
    # Los parámetros del pilar caen por su cuenta en cada mitad; lo pedido a mano va encima.
    por_red = _parametros_por_red(parametros)
    pedidos = {
        red: _parametros_de_pieza(plan.molde, red, por_red[red], plan.pilar)
        for red in ("instagram", "tiktok")
    }

    comun = dict(
        materia=forma.materia,
        nivel=forma.nivel,
        modelo=modelo,
        forzar=forzar,
        revisar_con_ia=True,
        molde=plan.molde,
        avisar=avisar,
    )
    guion_ig = redactar_fn(
        contenido,
        **comun,
        nombre=f"{base} IG",
        red=plan.ig.red,
        tema=plan.ig.tema,
        portada_estilo=plan.ig.portada_estilo,
        pistas=[*_pistas_instagram(forma), *([pista_ig] if pista_ig else [])],
        parametros=pedidos["instagram"],
        segundos_prometidos=55,
    )
    guion_tt = redactar_fn(
        contenido,
        **comun,
        nombre=f"{base} TikTok",
        red=plan.tiktok.red,
        tema=plan.tiktok.tema,
        portada_estilo=plan.tiktok.portada_estilo,
        pistas=[*_pistas_tiktok(forma), *([pista_tt] if pista_tt else [])],
        parametros=pedidos["tiktok"],
        segundos_prometidos=35,
    )

    if registrar:
        registrar(forma, [guion_ig, guion_tt], contenido)

    avisos: list[str] = []
    traza: list[str] = []
    for resultado_guion, red in ((guion_ig, "instagram"), (guion_tt, "tiktok")):
        traza.extend(getattr(resultado_guion, "parametros", []) or [])
        guion = getattr(resultado_guion, "guion", None)
        if guion is not None:
            avisos.extend(avisos_de_conducta(guion, plan.pilar, red))

    videos: list[Any] = []
    if render:
        videos = [
            crear_video_fn(guion_ig.ruta, calidad="final"),
            crear_video_fn(guion_tt.ruta, calidad="final"),
        ]
    return ResultadoPareja(
        forma=forma, plan=plan, guiones=[guion_ig, guion_tt], videos=videos, avisos=avisos,
        parametros=traza,
    )
