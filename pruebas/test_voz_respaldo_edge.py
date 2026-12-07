import tempfile
import unittest

from tpi_videos import voces
from tpi_videos.errores import ErrorMotor


class _RespaldoFalso:
    def __init__(self):
        self.llamadas = []

    def generate_from_text(self, text, cache_dir=None, path=None, **kwargs):
        self.llamadas.append(text)
        return {
            "input_text": text,
            "input_data": {"service": "edge-tts", "input_text": text},
            "original_audio": "respaldo.wav",
            "word_boundaries": [],
        }


class VozRespaldoEdgeTest(unittest.TestCase):
    def test_crear_servicio_gemini_conecta_respaldo_edge(self):
        servicio = voces.crear_servicio("gemini", "Charon", "+0%")
        self.assertIsNotNone(servicio.base._respaldo)
        self.assertIsInstance(servicio.base._respaldo, voces.EdgeTTSService)
        self.assertEqual(servicio.base._respaldo.voz, "es-CL-LorenzoNeural")

    def test_fallback_automatico_a_edge_cuando_gemini_agota_cuota(self):
        respaldo = _RespaldoFalso()
        with tempfile.TemporaryDirectory() as tmp:
            servicio = voces.GeminiTTSService(
                voz="Charon",
                estilo="Profe",
                cliente=object(),
                respaldo=respaldo,
                cache_dir=tmp,
            )
            orig = __import__("tpi_videos.voz_gemini", fromlist=["sintetizar"]).sintetizar

            def _sin_cuota(*args, **kwargs):
                raise ErrorMotor("Límite de cuota alcanzado (429 RESOURCE_EXHAUSTED)")

            import tpi_videos.voz_gemini as vg

            vg.sintetizar = _sin_cuota
            try:
                self.assertFalse(servicio.precargar(["Frase uno", "Frase dos"], cache_dir=tmp))
                self.assertTrue(servicio._en_respaldo)
                res = servicio.generate_from_text("Frase uno", cache_dir=tmp)
                self.assertEqual(res["original_audio"], "respaldo.wav")
                self.assertEqual(respaldo.llamadas, ["Frase uno"])
            finally:
                vg.sintetizar = orig


if __name__ == "__main__":
    unittest.main()
