"""La cuenta atrás del reto es una perilla del guion: opt-in, nunca se dispara sola.

Hoy el motor la enciende en cualquier TikTok con ``reto.respuesta``. Desde la Fase 2 el guion la
declara (``cuenta_atras: 5``) y, si no la declara, no hay barra ni segundos de más en el QC. La
duración de la barra sale de lo declarado, no de una constante global del motor.
"""

from __future__ import annotations

import unittest

import yaml

from tpi_videos.guion import Guion, SEGUNDOS_CUENTA_ATRAS, a_yaml, cuenta_atras_por_defecto
from tpi_videos.revision import revisar


def guion_reto(**extra) -> dict:
    """Un TikTok de reto con respuesta: el caso que antes activaba la cuenta automáticamente."""
    datos = {
        "titulo": "Reto",
        "materia": "matematica",
        "red": "tiktok",
        "molde": "reto",
        "gancho": "Piensa.",
        "enunciado": "Calcula.",
        "pasos": [{"voz": "Mira.", "tex": "x=2"}],
        "resultado": {"tex": "x=2", "voz": "Dos."},
        "reto": {"texto": "¿Otro?", "respuesta": "Tres."},
        "cierre": "Guárdalo.",
    }
    datos.update(extra)
    return datos


def escribir(datos: dict) -> str:
    return a_yaml(Guion.model_validate(datos).model_dump(exclude_none=True))


class PerillaDelGuionTest(unittest.TestCase):
    def test_un_guion_que_no_la_declara_no_cuenta(self):
        self.assertIsNone(Guion.model_validate(guion_reto()).cuenta_atras)

    def test_la_perilla_declara_los_segundos_que_dura_la_barra(self):
        self.assertEqual(Guion.model_validate(guion_reto(cuenta_atras=4)).cuenta_atras, 4)

    def test_cero_y_un_minuto_no_son_una_cuenta_posible(self):
        for segundos in (0, 61):
            with self.subTest(segundos=segundos):
                with self.assertRaises(Exception):
                    Guion.model_validate(guion_reto(cuenta_atras=segundos))

    def test_el_valor_por_defecto_sigue_siendo_cinco(self):
        """La pareja verde pide cinco segundos: el default no cambia, solo pasa a ser declarable."""
        self.assertEqual(cuenta_atras_por_defecto(), 5)
        self.assertEqual(int(cuenta_atras_por_defecto()), int(SEGUNDOS_CUENTA_ATRAS))


class TrazoEnElYamlTest(unittest.TestCase):
    def test_a_yaml_deja_la_perilla_como_la_escribio_el_autor(self):
        texto = escribir(guion_reto(cuenta_atras=4))
        self.assertIn("cuenta_atras: 4", texto)
        self.assertEqual(Guion.model_validate(yaml.safe_load(texto)).cuenta_atras, 4)

    def test_a_yaml_no_inventa_una_cuenta_que_nadie_pidio(self):
        self.assertNotIn("cuenta_atras", escribir(guion_reto()))


class CatalogoSinBarraTest(unittest.TestCase):
    def test_los_cinco_guiones_excluidos_siguen_sin_barra(self):
        from pathlib import Path
        from tpi_videos.guion import cargar_guion

        carpeta = Path(__file__).resolve().parents[1] / "guiones"
        nombres = ("pareja5_tiktok_sabias_que", "pareja6_tiktok_zoom", "sab12_1300_tiktok_logaritmo",
                   "sab12_2100_tiktok_richter", "vie11_1300_tiktok_monotonia")
        for nombre in nombres:
            with self.subTest(guion=nombre):
                self.assertIsNone(cargar_guion(carpeta / f"{nombre}.yaml").cuenta_atras)

    def test_pareja_verde_declara_cinco_segundos(self):
        from pathlib import Path
        from tpi_videos.guion import cargar_guion

        carpeta = Path(__file__).resolve().parents[1] / "guiones"
        for nombre in ("pareja4_tiktok_cateto", "pareja4_tiktok_hipotenusa"):
            self.assertEqual(cargar_guion(carpeta / f"{nombre}.yaml").cuenta_atras, 5)


class QcRespetaLaPerillaTest(unittest.TestCase):
    def test_sin_la_perilla_el_qc_no_suma_la_cuenta(self):
        self.assertEqual(revisar(Guion.model_validate(guion_reto()), "").segundos, 9.0)

    def test_el_qc_suma_lo_que_dura_la_cuenta(self):
        for segundos, total in ((5, 14.0), (3, 12.0)):
            with self.subTest(segundos=segundos):
                guion = Guion.model_validate(guion_reto(cuenta_atras=segundos))
                self.assertEqual(revisar(guion, "").segundos, total)


if __name__ == "__main__":
    unittest.main()
