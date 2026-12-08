import unittest
from pathlib import Path

import yaml

from tpi_videos.guion import Guion
from tpi_videos.revision import revisar


def _guion_tiktok() -> dict:
    ruta = Path("src/tpi_videos/plantillas/vista_previa.yaml")
    datos = yaml.safe_load(ruta.read_text(encoding="utf-8"))
    datos["red"] = "tiktok"
    return datos


class RevisionParejasTest(unittest.TestCase):
    def test_acepta_cuaderno_del_profe_en_tiktok(self):
        datos = _guion_tiktok()
        datos["tema"] = "cuaderno_del_profe"
        rev = revisar(Guion.model_validate(datos), "Guarda este ejercicio.")
        self.assertFalse(any("Parejas IG/TikTok:" in a.mensaje for a in rev.avisos), rev.avisos)

    def test_sugiere_pizarra_acrilica_si_tiktok_fuerza_consola(self):
        datos = _guion_tiktok()
        datos["tema"] = "consola_error"
        rev = revisar(Guion.model_validate(datos), "Guarda este ejercicio.")
        self.assertTrue(any("cuaderno_del_profe" in a.mensaje for a in rev.avisos), rev.avisos)

    def test_sugiere_cuenta_atras_en_reto_tiktok_sin_cuenta(self):
        datos = _guion_tiktok()
        datos["tema"] = "pizarra_acrilica"
        datos["molde"] = "reto"
        datos["reto"] = {
            "texto": "¿Cuánto da?",
            "voz": "¿Cuánto da?",
            "respuesta": {"texto": "4", "voz": "Cuatro."},
        }
        rev = revisar(Guion.model_validate(datos), "Guarda este ejercicio.")
        self.assertTrue(any("cuenta_atras: 5" in a.mensaje for a in rev.avisos), rev.avisos)


if __name__ == "__main__":
    unittest.main()
