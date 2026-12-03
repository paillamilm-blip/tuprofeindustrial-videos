"""La voz de un video entero en un solo pedido, cortada por sus silencios en un trozo por frase."""

import io
import unittest
import wave

import numpy as np

from tpi_videos.voz_completa import cortar, wav_de

SR = 24_000


def _tono(segundos, f=180.0):
    t = np.arange(int(segundos * SR)) / SR
    # sílabas: el volumen sube y baja 4 veces por segundo, con micro-silencios cortos (como al hablar)
    envolvente = (np.sin(2 * np.pi * 4 * t) > -0.6).astype(float)
    return 0.4 * np.sin(2 * np.pi * f * t) * envolvente


def _silencio(segundos):
    return np.zeros(int(segundos * SR))


def _wav(muestras):
    datos = (np.clip(muestras, -1, 1) * 32767).astype(np.int16).tobytes()
    salida = io.BytesIO()
    with wave.open(salida, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(datos)
    return salida.getvalue()


def _duracion(wav):
    with wave.open(io.BytesIO(wav), "rb") as w:
        return w.getnframes() / w.getframerate()


TEXTOS = ["Hola a todos.", "Hoy vemos por qué el volumen crece ocho veces.", "Sígueme."]


class CortarTest(unittest.TestCase):
    def _audio_de_tres(self, pausas=0.7):
        partes = [_silencio(0.2), _tono(0.9), _silencio(pausas), _tono(3.2), _silencio(pausas), _tono(0.6),
                  _silencio(0.3)]  # fmt: skip
        return _wav(np.concatenate(partes))

    def test_tres_frases_quedan_en_tres_trozos_con_su_duracion(self):
        trozos = cortar(self._audio_de_tres(), TEXTOS)
        self.assertEqual(len(trozos), 3)
        duraciones = [_duracion(t) for t in trozos]
        for real, esperado in zip(duraciones, (0.9, 3.2, 0.6), strict=True):
            self.assertAlmostEqual(real, esperado, delta=0.35)

    def test_los_trozos_suman_el_audio_sin_perder_voz(self):
        audio = self._audio_de_tres()
        trozos = cortar(audio, TEXTOS)
        self.assertLessEqual(sum(_duracion(t) for t in trozos), _duracion(audio) + 1e-6)
        self.assertGreater(sum(_duracion(t) for t in trozos), 4.7 - 0.3)

    def test_sin_silencios_claros_no_corta_a_ciegas(self):
        audio = _wav(_tono(5.0))
        self.assertIsNone(cortar(audio, TEXTOS))

    def test_una_sola_frase_es_el_audio_entero(self):
        audio = _wav(np.concatenate([_tono(1.0), _silencio(0.4)]))
        self.assertEqual(len(cortar(audio, ["Una sola frase."])), 1)

    def test_audio_roto_no_revienta(self):
        self.assertIsNone(cortar(b"no es un wav", TEXTOS))

    def test_wav_de_conserva_formato(self):
        muestras = (_tono(0.5) * 32767).astype(np.int16)
        with wave.open(io.BytesIO(wav_de(muestras, SR)), "rb") as w:
            self.assertEqual((w.getnchannels(), w.getsampwidth(), w.getframerate()), (1, 2, SR))


class ClienteContador:
    """Imita al SDK: cuenta pedidos y devuelve un audio con un tono por párrafo pedido."""

    def __init__(self, con_silencios=True):
        self.pedidos = []
        self.con_silencios = con_silencios
        self.interactions = self

    def create(self, **kw):
        import base64

        texto = kw["input"][0]["content"][0]["text"]
        self.pedidos.append(texto)
        parrafos = [p for p in texto.split("\n\n") if p.strip()]
        partes = [_silencio(0.2)]
        for p in parrafos:
            partes += [_tono(0.4 + 0.05 * len(p)), _silencio(0.7 if self.con_silencios else 0.0)]
        datos = base64.b64encode(_wav(np.concatenate(partes))).decode()
        return type("R", (), {"output_audio": type("A", (), {"data": datos})()})()


class _ConGemini(unittest.TestCase):
    def setUp(self):
        try:
            from tpi_videos import voces
        except ModuleNotFoundError:
            self.skipTest("manim no está instalado")
        import tempfile

        self.voces = voces
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)

    def _servicio(self, cliente):
        base = self.voces.GeminiTTSService(voz="Charon", estilo="Profe", cliente=cliente, cache_dir=self.tmp.name)
        return self.voces.ServicioConPausas(base, "gemini-tts", cache_dir=self.tmp.name)


class PrecargaGeminiTest(_ConGemini):
    def test_un_solo_pedido_para_todo_el_guion(self):
        cliente = ClienteContador()
        servicio = self._servicio(cliente)
        voces = ["¿Cuánto vale?", 'Primero llenamos el cubo. <break time="1s"/> Caben ocho.', "Sígueme."]
        self.assertTrue(self.voces.precargar_voz(servicio, voces))
        self.assertEqual(len(cliente.pedidos), 1)
        for v in voces:  # lo que pide la escena después: todo sale de la caché, sin otro pedido
            datos = servicio._wrap_generate_from_text(v)
            self.assertTrue((Path(self.tmp.name) / datos["original_audio"]).exists())
        self.assertEqual(len(cliente.pedidos), 1)
        self.assertIn("Caben ocho.", cliente.pedidos[0])

    def test_sin_silencios_vuelve_a_frase_por_frase(self):
        cliente = ClienteContador(con_silencios=False)
        servicio = self._servicio(cliente)
        voces = ["¿Cuánto vale?", "Primero llenamos el cubo.", "Sígueme."]
        from unittest.mock import patch

        with patch("tpi_videos.whisper_sync.disponible", return_value=False):  # sin Whisper en este equipo
            self.assertFalse(self.voces.precargar_voz(servicio, voces))
        for v in voces:
            servicio._wrap_generate_from_text(v)
        self.assertEqual(len(cliente.pedidos), 1 + len(voces))  # el intento completo + una por frase

    def test_si_el_pedido_completo_falla_sigue_frase_por_frase(self):
        from tpi_videos.errores import ErrorMotor

        class Falla(ClienteContador):
            def create(self, **kw):
                if not self.pedidos:
                    self.pedidos.append("falló")
                    raise ErrorMotor("Gemini no respondió.", transitorio=True)
                return super().create(**kw)

        cliente = Falla()
        servicio = self._servicio(cliente)
        self.assertFalse(self.voces.precargar_voz(servicio, ["Hola.", "Chao."]))
        servicio._wrap_generate_from_text("Hola.")
        self.assertEqual(len(cliente.pedidos), 2)

    def test_otras_voces_no_cambian(self):
        servicio = self.voces.crear_servicio("silencio", "", "+0%")
        self.assertFalse(self.voces.precargar_voz(servicio, ["Hola."]))

    def test_lo_que_ya_estaba_en_cache_no_se_vuelve_a_pedir(self):
        cliente = ClienteContador()
        servicio = self._servicio(cliente)
        voces = ["Hola a todos.", "Esto es un dato."]
        self.voces.precargar_voz(servicio, voces)
        self.assertFalse(self.voces.precargar_voz(servicio, voces))  # nada nuevo que pedir
        self.assertEqual(len(cliente.pedidos), 1)


from pathlib import Path  # noqa: E402


class EscenaPrecargaTest(unittest.TestCase):
    """La escena pide la voz de TODO el video antes del primer bloque (y solo el gancho en el clip)."""

    def _correr(self, solo_gancho):
        try:
            from manim import tempconfig

            from tpi_videos import escena
            from tpi_videos.entorno import latex_disponible
        except ModuleNotFoundError:
            self.skipTest("manim no está instalado")
        if not all(latex_disponible()):
            self.skipTest("LaTeX no está instalado")
        import contextvars
        import tempfile
        from unittest.mock import patch

        from pruebas.datos_didacticos import datos_base
        from tpi_videos.config import Marca
        from tpi_videos.guion import Guion
        from tpi_videos.temas import Tema

        guion = Guion.model_validate(datos_base())
        llamadas = []
        config = {"frame_height": 16, "frame_width": 9, "pixel_height": 160, "pixel_width": 90,
                  "frame_rate": 10, "skip_animations": True, "write_to_movie": False}  # fmt: skip
        with tempfile.TemporaryDirectory() as carpeta, tempconfig({**config, "media_dir": carpeta}):
            opciones = escena.OpcionesEscena(
                "silencio", "", "+0%", Path(carpeta) / "t.json", solo_gancho=solo_gancho
            )
            video = escena.VideoEjercicio(guion, Marca(), Tema(nombre="T"), opciones)
            with patch.object(escena, "precargar_voz", side_effect=lambda s, v: llamadas.append(v)):
                contextvars.copy_context().run(video.construct)
        return guion, llamadas

    def test_video_entero(self):
        from tpi_videos.config import Marca

        guion, llamadas = self._correr(False)
        self.assertEqual(llamadas, [[v for _, v in guion.textos_de_voz(Marca().cierre.voz)]])

    def test_solo_el_gancho(self):
        guion, llamadas = self._correr(True)
        self.assertEqual(llamadas, [[guion.gancho.voz_final]])


def _reconocidas(textos, inicio=0.2, por_palabra=0.3):
    """Lo que devolvería Whisper: cada palabra del guion, una tras otra, sin silencios entre frases."""
    salida, t = [], inicio
    for texto in textos:
        for palabra in texto.split():
            salida.append((palabra, t, t + por_palabra * 0.9))
            t += por_palabra
    return salida, t


class CortarConComasTest(unittest.TestCase):
    """Gemini deja pausas de coma dentro de la frase: no son fronteras entre frases."""

    TEXTOS = ["Hola a todos.", "Hoy vemos por qué el volumen crece ocho veces.", "Sígueme."]

    def _audio_con_comas(self):
        partes = [_silencio(0.2), _tono(1.0), _silencio(0.35), _tono(0.8), _silencio(0.8),
                  _tono(0.6), _silencio(0.35), _tono(0.6), _silencio(0.8), _tono(0.6),
                  _silencio(0.3)]  # fmt: skip
        return _wav(np.concatenate(partes))

    def _oidas(self):
        """Whisper oyó cada palabra real donde suena: la coma parte «Hola a | todos.» y la frase 2."""
        plan = [[(0.2, 1.2, 2), (1.55, 2.35, 1)], [(3.15, 3.75, 5), (4.10, 4.70, 4)], [(5.50, 6.10, 1)]]
        salida = []
        for texto, segmentos in zip(self.TEXTOS, plan, strict=True):
            palabras = texto.split()
            i = 0
            for ini, fin, n in segmentos:
                for k in range(n):
                    a = ini + (fin - ini) * k / n
                    b = ini + (fin - ini) * (k + 1) / n
                    salida.append((palabras[i], a, b))
                    i += 1
        return salida

    def test_con_whisper_las_comas_no_roban_el_corte(self):
        from tpi_videos.voz_completa import cortar

        trozos = cortar(self._audio_con_comas(), self.TEXTOS, self._oidas())
        self.assertIsNotNone(trozos)
        for trozo, esperado in zip(trozos, (2.15, 1.55, 0.6), strict=True):
            self.assertAlmostEqual(_duracion(trozo), esperado, delta=0.3)

    def test_sin_whisper_una_coma_no_vale_como_frontera(self):
        from tpi_videos.voz_completa import cortar

        # Sin Whisper no se puede saber dónde termina cada frase: mejor no cortar (frase por frase).
        self.assertIsNone(cortar(self._audio_con_comas(), self.TEXTOS))

    def test_con_whisper_que_oye_otra_cosa_no_corta_a_ciegas(self):
        from tpi_videos.voz_completa import cortar

        otras = [("ruido", 0.2 + i * 0.3, 0.45 + i * 0.3) for i in range(13)]
        self.assertIsNone(cortar(self._audio_con_comas(), self.TEXTOS, otras))


class CortarPorPalabrasTest(unittest.TestCase):
    """Sin silencios claros, el corte sale de dónde Whisper oyó cada palabra (como XCris)."""

    def test_corta_entre_la_ultima_palabra_de_una_frase_y_la_primera_de_la_siguiente(self):
        from tpi_videos.voz_completa import cortar_por_palabras

        reconocidas, fin = _reconocidas(TEXTOS)
        audio = _wav(_tono(fin + 0.3))  # voz continua: cortar() no puede
        self.assertIsNone(cortar(audio, TEXTOS))
        trozos = cortar_por_palabras(audio, TEXTOS, reconocidas)
        self.assertEqual(len(trozos), 3)
        for trozo, texto in zip(trozos, TEXTOS, strict=True):
            self.assertAlmostEqual(_duracion(trozo), 0.3 * len(texto.split()), delta=0.35)

    def test_whisper_que_oye_otra_cosa_no_corta(self):
        from tpi_videos.voz_completa import cortar_por_palabras

        otras = [("palabra", 0.2 + i * 0.3, 0.45 + i * 0.3) for i in range(12)]
        self.assertIsNone(cortar_por_palabras(_wav(_tono(4.0)), TEXTOS, otras))

    def test_sin_palabras_no_corta(self):
        from tpi_videos.voz_completa import cortar_por_palabras

        self.assertIsNone(cortar_por_palabras(_wav(_tono(4.0)), TEXTOS, []))

    def test_numeros_dichos_en_palabras_igual_alinean(self):
        from tpi_videos.voz_completa import cortar_por_palabras

        textos = ["El cubo mide 4 cm.", "El grande mide 8 cm.", "Ocho veces más."]
        oidas = ["El cubo mide cuatro centímetros.", "El grande mide ocho centímetros.", "Ocho veces más."]
        reconocidas, fin = _reconocidas(oidas)
        trozos = cortar_por_palabras(_wav(_tono(fin + 0.3)), textos, reconocidas)
        self.assertEqual(len(trozos), 3)


class FronterasReconocidasTest(unittest.TestCase):
    TEXTOS = [
        "El resorte empieza sano.",
        "Luego aplicamos carga creciente.",
        "Finalmente quitamos toda fuerza.",
    ]

    def _audio_y_palabras(self, textos=None):
        textos = textos or self.TEXTOS
        partes, reconocidas, inicio = [_silencio(0.2)], [], 0.2
        for texto in textos:
            palabras, fin = _reconocidas([texto], inicio=inicio)
            reconocidas.extend(palabras)
            partes.extend([_tono(fin - inicio), _silencio(0.6)])
            inicio = fin + 0.6
        return _wav(np.concatenate(partes)), reconocidas

    def _no_corta(self, audio, textos, reconocidas):
        from tpi_videos.voz_completa import cortar_por_palabras

        for funcion in (cortar, cortar_por_palabras):
            with self.subTest(cortador=funcion.__name__):
                self.assertTrue(funcion(audio, textos, reconocidas) is None, "Aceptó una frontera sin respaldo")

    def test_frase_omitida_no_se_oculta_con_la_coincidencia_global(self):
        audio, reconocidas = self._audio_y_palabras()
        self._no_corta(audio, self.TEXTOS, reconocidas[:4] + reconocidas[8:])

    def test_palabra_omitida_en_la_frontera_no_se_interpela(self):
        audio, reconocidas = self._audio_y_palabras()
        for indice in (3, 4):
            with self.subTest(palabra=indice):
                self._no_corta(audio, self.TEXTOS, reconocidas[:indice] + reconocidas[indice + 1:])

    def test_frase_con_solo_los_extremos_reconocidos_no_es_suficiente(self):
        textos = [self.TEXTOS[0], "Después medimos cuánto se estira realmente.", self.TEXTOS[2]]
        audio, reconocidas = self._audio_y_palabras(textos)
        self._no_corta(audio, textos, reconocidas[:5] + reconocidas[9:])

    def test_reemplazo_que_cruza_la_frontera_no_inventa_el_corte(self):
        audio, reconocidas = self._audio_y_palabras()
        for indice in (3, 4):
            _, inicio, fin = reconocidas[indice]
            reconocidas[indice] = ("desconocida", inicio, fin)
        self._no_corta(audio, self.TEXTOS, reconocidas)

    def test_omision_interior_con_fronteras_reconocidas_conserva_los_cortes(self):
        from tpi_videos.voz_completa import cortar_por_palabras

        audio, reconocidas = self._audio_y_palabras()
        for funcion in (cortar, cortar_por_palabras):
            with self.subTest(cortador=funcion.__name__):
                completos = funcion(audio, self.TEXTOS, reconocidas)
                incompletos = funcion(audio, self.TEXTOS, reconocidas[:5] + reconocidas[6:])
                self.assertEqual(len(completos), 3)
                self.assertEqual(incompletos, completos)


class PrecargaConWhisperTest(_ConGemini):
    def test_sin_silencios_alinea_con_whisper_y_sigue_siendo_un_pedido(self):
        from unittest.mock import patch

        cliente = ClienteContador(con_silencios=False)
        servicio = self._servicio(cliente)
        voces = ["¿Cuánto vale?", "Primero llenamos el cubo.", "Sígueme."]
        reconocidas, _ = _reconocidas(voces)
        with (
            patch("tpi_videos.whisper_sync.disponible", return_value=True),
            patch("tpi_videos.whisper_sync.transcribir", return_value=reconocidas) as transcribir,
        ):
            self.assertTrue(self.voces.precargar_voz(servicio, voces))
        self.assertEqual(transcribir.call_count, 1)
        for v in voces:
            servicio._wrap_generate_from_text(v)
        self.assertEqual(len(cliente.pedidos), 1)

    def test_sin_whisper_vuelve_a_frase_por_frase(self):
        from unittest.mock import patch

        cliente = ClienteContador(con_silencios=False)
        servicio = self._servicio(cliente)
        with patch("tpi_videos.whisper_sync.disponible", return_value=False):
            self.assertFalse(self.voces.precargar_voz(servicio, ["Hola.", "Chao."]))

    def test_si_whisper_falla_vuelve_a_frase_por_frase(self):
        from unittest.mock import patch

        from tpi_videos.errores import ErrorMotor

        cliente = ClienteContador(con_silencios=False)
        servicio = self._servicio(cliente)
        with (
            patch("tpi_videos.whisper_sync.disponible", return_value=True),
            patch("tpi_videos.whisper_sync.transcribir", side_effect=ErrorMotor("sin modelo")),
        ):
            self.assertFalse(self.voces.precargar_voz(servicio, ["Hola.", "Chao."]))


class PrecargaConComasTest(_ConGemini):
    """La voz completa trae pausas de coma: el pedido único igual queda bien cortado, frase por frase."""

    def test_frase_no_reconocida_no_contamina_cache_y_se_pide_por_separado(self):
        from unittest.mock import patch

        caso = CortarConComasTest()
        audio, textos = caso._audio_con_comas(), caso.TEXTOS
        servicio = self._servicio(ClienteContador())
        with (
            patch("tpi_videos.voz_gemini.sintetizar", return_value=audio),
            patch("tpi_videos.whisper_sync.disponible", return_value=True),
            patch("tpi_videos.whisper_sync.transcribir", return_value=caso._oidas()[3:]),
        ):
            self.assertFalse(self.voces.precargar_voz(servicio, textos))
        for texto in textos:
            self.assertIsNone(servicio.base.get_cached_result(servicio.base._datos(texto), self.tmp.name))
            datos = servicio._wrap_generate_from_text(texto)
            pieza = (Path(self.tmp.name) / datos["original_audio"]).read_bytes()
            self.assertGreater(_duracion(pieza), 0.4 + 0.05 * len(texto))

    def test_precargar_corta_en_el_silencio_de_parrafo_no_en_la_coma(self):
        from unittest.mock import patch

        caso = CortarConComasTest()
        audio, reconocidas, textos = caso._audio_con_comas(), caso._oidas(), caso.TEXTOS
        servicio = self._servicio(ClienteContador())
        with (
            patch("tpi_videos.voz_gemini.sintetizar", return_value=audio) as sintetizar,
            patch("tpi_videos.whisper_sync.disponible", return_value=True),
            patch("tpi_videos.whisper_sync.transcribir", return_value=reconocidas),
        ):
            self.assertTrue(self.voces.precargar_voz(servicio, textos))
        self.assertEqual(sintetizar.call_count, 1)  # un solo pedido para todo el guion
        for texto, esperado in zip(textos, (2.15, 1.55, 0.6), strict=True):
            datos = servicio.base.get_cached_result(servicio.base._datos(texto), self.tmp.name)
            self.assertIsNotNone(datos)
            pieza = (Path(self.tmp.name) / datos["original_audio"]).read_bytes()
            self.assertAlmostEqual(_duracion(pieza), esperado, delta=0.35)
