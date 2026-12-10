"""El aviso de gancho saturado (Lección 37) distingue el gráfico alto de la tarjeta ancha.

Una pregunta larga con fórmula y un ``grafico_funcion`` deja la curva sin franja: eso es lo que
vigila el aviso. Una tarjeta ancha y baja (la mecánica en vivo, un proyectil) convive con la misma
pregunta y la misma fórmula: así se ve la pareja 1 entregada, y avisar ahí sería un falso positivo.
"""

import unittest

from tpi_videos.guion import Guion
from tpi_videos.revision import revisar

TEXTO_LARGO = "¿El ochenta por ciento falla al leer dónde sube una función?"
AVISO = "gancho con texto largo + tex + visual"


def _guion(visual: dict) -> Guion:
    return Guion.model_validate(
        {
            "titulo": "Prueba de gancho",
            "materia": "matematica",
            "gancho": {
                "texto": TEXTO_LARGO,
                "voz": "El ochenta por ciento confunde dónde sube la curva con el valor de ye.",
                "tex": "f(x) = -x^3 + 3x",
                "visual": visual,
            },
            "enunciado": {"texto": "Analiza la función.", "voz": "Analizamos la función."},
            "pasos": [{"nota": "Paso 1", "tex": "x = 1", "voz": "Evaluamos en uno."}],
            "resultado": {"tex": "x = 1", "voz": "La respuesta es uno."},
        }
    )


def _avisos_de_gancho(guion: Guion) -> list[str]:
    rev = revisar(guion, "Guarda este ejercicio.")
    return [a.mensaje for a in rev.avisos if a.donde == "gancho"]


class AvisoGanchoSaturadoTest(unittest.TestCase):
    def test_avisa_con_grafico_de_funcion_alto(self):
        guion = _guion(
            {
                "tipo": "grafico_funcion",
                "funcion": "-x**3 + 3*x",
                "rango": [-2.2, 2.2],
                "marcar": [-1.0, 1.0],
            }
        )
        self.assertTrue(any(AVISO in m for m in _avisos_de_gancho(guion)))

    def test_no_avisa_con_tarjeta_ancha_y_baja(self):
        guion = _guion({"tipo": "proyectil", "velocidad": "24 m/s", "angulo": 45})
        self.assertFalse(any(AVISO in m for m in _avisos_de_gancho(guion)))


if __name__ == "__main__":
    unittest.main()