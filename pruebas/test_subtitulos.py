"""Las páginas de subtítulo estilo CapCut no parten un número hablado.

«uno coma diecinueve» es un solo dato (1,19); si el corte de página cae entre «uno» y
«coma», en pantalla queda «DIVIDIMOS POR UNO» y se lee como un error.
"""

from __future__ import annotations

import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import wave

from tpi_videos.errores import ErrorMotor
from tpi_videos.subtitulos import Palabra, agrupar, limpiar, palabras_de_bloques


def _palabras(texto: str) -> list[Palabra]:
    """Palabras seguidas, sin pausas: así sólo manda el límite de palabras/caracteres."""
    salida = []
    t = 0.0
    for w in texto.split():
        salida.append(Palabra(w, t, t + 0.4))
        t += 0.5
    return salida


def _paginas(grupos: list[list[Palabra]]) -> list[str]:
    return [" ".join(limpiar(p.texto) for p in g) for g in grupos]


class PruebasAgrupar(unittest.TestCase):
    def test_numero_con_coma_viaja_junto(self):
        grupos = agrupar(_palabras("Dividimos por uno coma diecinueve y obtenemos cincuenta mil pesos"), 3, 16)
        self.assertIn("uno coma diecinueve", " | ".join(_paginas(grupos)))

    def test_no_deja_uno_colgado_de_la_coma(self):
        grupos = agrupar(_palabras("Total equivale a ciento diecinueve por ciento de uno coma diecinueve neto"), 3, 16)
        for g in grupos[:-1]:
            ultima = limpiar(g[-1].texto).lower()
            siguiente = limpiar(grupos[grupos.index(g) + 1][0].texto).lower()
            self.assertFalse(ultima == "uno" and siguiente == "coma", "el número quedó partido")

    def test_sin_coma_respeta_el_limite_de_palabras(self):
        grupos = agrupar(_palabras("Restamos el neto al total y nos da nueve mil quinientos"), 3, 40)
        for g in grupos:
            self.assertLessEqual(len(g), 3, "sin número, el tope de palabras sigue mandando")


class MarcasWhisperTest(unittest.TestCase):
    texto = "Mira el resorte. Retiramos la carga. Quedan cinco centímetros."
    completas = [
        ("Mira", 0.4, 0.7), ("el", 0.7, 0.8), ("resorte.", 0.8, 1.3),
        ("Retiramos", 2.0, 2.4), ("la", 2.4, 2.5), ("carga.", 2.5, 2.9),
        ("Quedan", 3.8, 4.1), ("5", 4.1, 4.4), ("centímetros.", 4.4, 4.9),
    ]

    def _bloque(self, carpeta, texto, reconocidas):
        audio = carpeta / "voz.wav"
        with wave.open(str(audio), "wb") as wav:
            wav.setparams((1, 2, 16000, 0, "NONE", "not compressed"))
            wav.writeframes(b"\0\0" * 16000 * 6)
        cache = carpeta / "voz.wav.whisper-base.json"
        cache.write_text(json.dumps(reconocidas), encoding="utf-8")
        return {
            "texto": texto, "audio": str(audio), "inicio": 10.0, "duracion": 6.0,
            "servicio": "gemini", "marcas": "estimadas", "palabras": [],
        }, cache

    def test_relee_el_audio_si_falta_una_frase_o_el_principio(self):
        for incompletas in (self.completas[3:], self.completas[:3] + self.completas[6:]):
            with self.subTest(incompletas=incompletas), TemporaryDirectory() as tmp:
                bloque, cache = self._bloque(Path(tmp), self.texto, incompletas)
                original = cache.read_bytes()
                with (
                    patch("tpi_videos.whisper_sync.disponible", return_value=True),
                    patch("tpi_videos.whisper_sync._modelo") as modelo,
                ):
                    modelo.return_value.transcribe.return_value = {"segments": [{"words": [
                        {"word": t, "start": a, "end": b} for t, a, b in self.completas
                    ]}]}
                    palabras, fuentes = palabras_de_bloques([bloque])
                    self.assertEqual((palabras[0].inicio, palabras[0].fin), (10.4, 10.7))
                    self.assertEqual((palabras[3].inicio, palabras[3].fin), (12.0, 12.4))
                    self.assertEqual(palabras[7].texto, "cinco")
                    self.assertEqual(palabras[7].inicio, 14.1)
                    self.assertEqual(fuentes, {"whisper"})
                    self.assertIsNone(modelo.return_value.transcribe.call_args.kwargs["initial_prompt"])
                    self.assertEqual(cache.read_bytes(), original)
                    modelo.reset_mock()
                    self.assertEqual(palabras_de_bloques([bloque])[0], palabras)
                    modelo.assert_not_called()

    def test_no_inventa_tiempos_si_ambos_reconocimientos_omiten_texto(self):
        with TemporaryDirectory() as tmp:
            bloque, _ = self._bloque(Path(tmp), self.texto, self.completas[3:])
            with (
                patch("tpi_videos.whisper_sync.disponible", return_value=True),
                patch("tpi_videos.whisper_sync._modelo") as modelo,
            ):
                modelo.return_value.transcribe.return_value = {"segments": [{"words": [
                    {"word": t, "start": a, "end": b} for t, a, b in self.completas[3:]
                ]}]}
                with self.assertRaises(ErrorMotor):
                    palabras_de_bloques([bloque])

    def test_numeros_en_cifras_conservan_tiempos_sin_reconocer_de_nuevo(self):
        with TemporaryDirectory() as tmp:
            bloque, _ = self._bloque(Path(tmp), self.texto, self.completas)
            with (
                patch("tpi_videos.whisper_sync.disponible", return_value=True),
                patch("tpi_videos.whisper_sync._modelo", side_effect=AssertionError("no necesita ASR")),
            ):
                palabras, fuentes = palabras_de_bloques([bloque])
            self.assertEqual(palabras[7], Palabra("cinco", 14.1, 14.4))
            self.assertEqual(fuentes, {"whisper"})

    def test_estimar_es_una_eleccion_explicita(self):
        with TemporaryDirectory() as tmp:
            bloque, _ = self._bloque(Path(tmp), self.texto, [])
            with patch("tpi_videos.whisper_sync.transcribir", side_effect=AssertionError("sin ASR")):
                palabras, fuentes = palabras_de_bloques([bloque], modo="estimado")
            self.assertEqual(" ".join(p.texto for p in palabras), self.texto)
            self.assertEqual(fuentes, {"estimado"})


if __name__ == "__main__":
    unittest.main()
