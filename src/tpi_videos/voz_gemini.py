"""La voz de Gemini (Gemini TTS): natural, y se le puede pedir el tono con palabras.

Usa la misma clave de Gemini que el redactor. A diferencia de edge-tts no entrega el tiempo de cada
palabra: los subtítulos se sincronizan con Whisper si está instalado y, si no, se reparten sobre la
duración real del audio. Este módulo no depende de Manim (se prueba sin él); el servicio que usa la
escena está en ``voces.GeminiTTSService``.
"""

from __future__ import annotations

import base64
import re
from typing import Any

from .errores import ErrorMotor

MODELO_TTS = "gemini-3.8-flash-tts"
MODELOS_TTS = (
    "gemini-3.8-flash-tts",
    "gemini-3.8-flash-lite-tts",
    "gemini-3.1-flash-tts-preview",
    "gemini-2.5-flash-preview-tts",
)
SEGUNDOS_DE_ESPERA = 45  # por frase: más que esto es que Gemini no está respondiendo
# Límite de RELOJ por frase. El timeout del SDK es por lectura: una respuesta que gotea un byte cada
# pocos segundos (o una conexión medio cerrada) no lo dispara nunca y el video queda colgado. Con 2
# intentos de 45 s y sus pausas, 2 minutos sin audio ya es que no va a llegar.
LIMITE_POR_FRASE = 120.0
LIMITE_COMPLETO = 300.0  # la voz de un video entero en un solo pedido (voz_completa)
VOZ_POR_DEFECTO = "Charon"  # «Informative»: la que más suena a profesor explicando

# Las 30 voces de estudio de Gemini y su carácter (docs: Text-to-speech · Voice options).
VOCES: dict[str, str] = {
    "Zephyr": "luminosa", "Puck": "animada", "Charon": "informativa", "Kore": "firme",
    "Fenrir": "entusiasta", "Leda": "juvenil", "Orus": "firme", "Aoede": "ligera",
    "Callirrhoe": "relajada", "Autonoe": "luminosa", "Enceladus": "susurrante", "Iapetus": "clara",
    "Umbriel": "relajada", "Algieba": "suave", "Despina": "suave", "Erinome": "clara",
    "Algenib": "grave", "Rasalgethi": "informativa", "Laomedeia": "animada", "Achernar": "suave",
    "Alnilam": "firme", "Schedar": "pareja", "Gacrux": "madura", "Pulcherrima": "directa",
    "Achird": "amistosa", "Zubenelgenubi": "casual", "Vindemiatrix": "amable", "Sadachbia": "vivaz",
    "Sadaltager": "sabia", "Sulafat": "cálida",
}  # fmt: skip

ESTILO_POR_DEFECTO = (
    "Profesor chileno joven y cercano, con acento chileno suave, que le explica a un estudiante de "
    "enseñanza media. Habla con calma y claridad, como conversando, sin leer: marca las pausas entre "
    "ideas, sube el ánimo en los descubrimientos y nunca suena a locutor de radio."
)

MATICES_MOLDE: dict[str, str] = {
    "reto": "Tono ágil y desafiante, como lanzando un reto rápido en clase.",
    "tres_errores": "Tono cómplice al advertir el error típico y firme al mostrar la corrección.",
    "mito_realidad": "Contrasta el mito con ligera duda y la realidad con seguridad.",
    "pov": "Tono cercano y empático, como acompañando al estudiante antes de la prueba.",
    "dato_nocturno": "Ritmo tranquilo y reflexivo, con tono de dato curioso que invita a pensar.",
    "nadie_te_enseno": "Tono revelador y práctico, como compartiendo un atajo clave.",
}

MATICES_RED: dict[str, str] = {
    "tiktok": "Ritmo ágil y directo.",
    "instagram": "Ritmo claro y pausado para seguir cada paso.",
}


def es_voz_de_gemini(nombre: str | None) -> bool:
    nombre = (nombre or "").strip()
    return nombre in VOCES or nombre.startswith(("voice_", "voicekey_"))  # las propias (diseñadas o clonadas)


def voz_de_gemini(nombre: str | None) -> str:
    """La voz pedida si es de Gemini; si es una voz de edge («es-CL-LorenzoNeural») o nada, la de siempre."""
    return nombre.strip() if es_voz_de_gemini(nombre) else VOZ_POR_DEFECTO  # type: ignore[union-attr]


def estilo_con_ritmo(
    estilo: str | None,
    velocidad: str | None,
    molde: str | None = None,
    red: str | None = None,
) -> str:
    """Gemini no tiene un control de velocidad en porcentaje: el ritmo y matiz se piden con palabras."""
    texto = (estilo or "").strip() or ESTILO_POR_DEFECTO
    if molde and molde in MATICES_MOLDE:
        texto += f" {MATICES_MOLDE[molde]}"
    if red and red in MATICES_RED:
        texto += f" {MATICES_RED[red]}"
    m = re.fullmatch(r"([+-])(\d{1,3})%", (velocidad or "").strip())
    if m:
        cuanto = int(m.group(2)) * (1 if m.group(1) == "+" else -1)
        if cuanto >= 10:
            texto += " Ritmo ágil."
        elif cuanto <= -10:
            texto += " Ritmo pausado, sin apuro."
    return texto


def _audio_de(respuesta: Any) -> bytes:
    """El WAV de la respuesta: ``output_audio`` en el SDK; si no viene, el último bloque de audio."""
    audio = getattr(respuesta, "output_audio", None)
    datos = getattr(audio, "data", None)
    if not datos:
        for paso in reversed(list(getattr(respuesta, "steps", None) or [])):
            for parte in reversed(list(getattr(paso, "content", None) or [])):
                if getattr(parte, "type", None) == "audio" and getattr(parte, "data", None):
                    datos = parte.data
                    break
            if datos:
                break
    if not datos:
        raise ErrorMotor(
            "Gemini no devolvió audio para la voz.",
            ayuda="Repite el comando; si sigue pasando, usa por ahora --voz edge.",
            transitorio=True,
        )
    audio = base64.b64decode(datos) if isinstance(datos, str) else bytes(datos)
    if not audio.startswith(b"RIFF"):
        # 2.5-flash-preview-tts a veces entrega PCM crudo (24 kHz, 16-bit mono) sin cabecera RIFF
        import io
        import wave

        buf = io.BytesIO()
        with wave.open(buf, "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(24_000)
            w.writeframes(audio)
        return buf.getvalue()
    return audio


def cliente_tts() -> Any:
    from google import genai
    from google.genai import types

    from .ia import args_httpx, clave_obligatoria

    # Una frase se sintetiza en segundos: si Gemini no responde en 45 s, algo pasa. Con 2 intentos, el
    # peor caso es ~1,5 min de espera antes del aviso, no los 15 que daban 3 intentos de 5 min.
    reintentos = types.HttpRetryOptions(
        attempts=2, initial_delay=2.0, max_delay=10.0, http_status_codes=[500, 502, 503, 504]
    )
    args = args_httpx()
    return genai.Client(
        api_key=clave_obligatoria(),
        http_options=types.HttpOptions(
            api_version="v1beta", timeout=SEGUNDOS_DE_ESPERA * 1000, retry_options=reintentos,
            client_args=args, async_client_args=args,
        ),
    )


def sintetizar(
    texto: str, voz: str = VOZ_POR_DEFECTO, estilo: str = ESTILO_POR_DEFECTO,
    modelo: str = MODELO_TTS, cliente: Any = None, limite: float | None = None,
) -> bytes:  # fmt: skip
    """El audio WAV (24 kHz, mono) de ``texto`` dicho por ``voz`` con el tono de ``estilo``."""
    from . import ia

    cliente = cliente or cliente_tts()
    modelos = [modelo, *[m for m in MODELOS_TTS if m != modelo]] if modelo in MODELOS_TTS else [modelo]
    ultimo_error = None

    for m in modelos:
        def pedir(con_estilo: bool = True, modelo_actual: str = m) -> Any:
            bloque: dict[str, Any] = {"type": "text", "text": texto}
            if con_estilo and estilo:
                bloque["annotations"] = [{"type": "speech_metadata", "style": estilo}]
            return cliente.interactions.create(
                model=modelo_actual,
                input=[{"type": "user_input", "content": [bloque]}],
                response_format={"type": "audio"},
                generation_config={"speech_config": [{"voice": voz}]},
            )

        try:
            try:
                respuesta = _con_limite(pedir, LIMITE_POR_FRASE if limite is None else limite)
            except Exception as e:
                # 2.5-flash-preview-tts no admite annotations de speech_metadata: reintenta sin ellas
                msg = str(e).lower()
                if "speech metadata" in msg or "speech annotations" in msg:
                    respuesta = _con_limite(lambda: pedir(False), LIMITE_POR_FRASE if limite is None else limite)
                else:
                    raise
            return _audio_de(respuesta)
        except ErrorMotor:
            raise
        except Exception as e:
            if ia.vale_probar_otro_modelo(e):
                ultimo_error = e
                continue
            error = ia.explicar_error(e, m)
            error.ayuda = (error.ayuda + " " if error.ayuda else "") + "Mientras tanto puedes usar --voz edge."
            raise error from e

    if ultimo_error:
        error = ia.explicar_error(ultimo_error, modelo)
        error.ayuda = (error.ayuda + " " if error.ayuda else "") + "Mientras tanto puedes usar --voz edge."
        raise error


def _con_limite(funcion: Any, segundos: float) -> Any:
    """Límite de reloj por frase: el patrón compartido con el redactor vive en ``ia.con_limite``."""
    from . import ia

    return ia.con_limite(
        funcion,
        segundos,
        f"La voz de Gemini no respondió en {segundos:.0f} s para una frase.",
        ayuda="Repite el comando en un rato. Mientras tanto puedes usar --voz edge.",
    )
