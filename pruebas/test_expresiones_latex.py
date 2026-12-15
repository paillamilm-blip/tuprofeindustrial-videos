"""Regla global: toda expresión matemática, física o de ingeniería va en LaTeX (tex:)."""

import unittest

from tpi_videos.guion import Guion
from tpi_videos.redactor import GuionIA, MetadatosIA, PasoIA, a_guion
from tpi_videos.revision import revisar


def _guion_base(enunciado: dict) -> Guion:
    return Guion.model_validate(
        {
            "titulo": "Límites al infinito",
            "materia": "matematica",
            "nivel": "Cálculo 1",
            "gancho": {"texto": "Límites en segundos", "voz": "Resolvamos este límite."},
            "enunciado": enunciado,
            "pasos": [
                {
                    "nota": "Término dominante",
                    "tex": r"\lim_{x\to\infty} \frac{3x^2}{2x^2} = \frac{3}{2}",
                    "voz": "Tomamos los términos dominantes.",
                }
            ],
            "resultado": {"tex": r"\frac{3}{2}", "voz": "El resultado es tres medios."},
        }
    )


class ExpresionesLatexTest(unittest.TestCase):
    def test_enunciado_con_expresion_plana_sin_tex_emite_advertencia(self):
        guion = _guion_base(
            {
                "texto": "Calcula lim (3x² + 5) / (2x² - 1) cuando x → ∞.",
                "voz": "Calcula el límite cuando equis tiende a infinito.",
            }
        )
        avisos = [a.mensaje for a in revisar(guion, "") .avisos]
        self.assertTrue(any("expresión matemática/física en texto plano" in m for m in avisos))

    def test_enunciado_con_tex_no_emite_advertencia(self):
        guion = _guion_base(
            {
                "texto": "Calcula el límite:",
                "tex": r"\lim_{x\to\infty} \frac{3x^2 + 5}{2x^2 - 1}",
                "voz": "Calcula el límite cuando equis tiende a infinito.",
            }
        )
        avisos = [a.mensaje for a in revisar(guion, "").avisos]
        self.assertFalse(any("expresión matemática/física en texto plano" in m for m in avisos))

    def test_a_guion_incluye_enunciado_tex(self):
        ia = GuionIA(
            es_contenido_educativo=True,
            motivo="",
            idea_central="Calcular límites racionales al infinito.",
            confusion_tipica="Dividir todo por la mayor potencia innecesariamente.",
            titulo="Límites al infinito",
            materia="matematica",
            nivel="Cálculo 1",
            gancho_texto="Límites al infinito",
            gancho_voz="Mira cómo resolver límites al infinito.",
            enunciado_texto="Calcula el límite:",
            enunciado_tex=r"\lim_{x\to\infty} \frac{3x^2 + 5}{2x^2 - 1}",
            enunciado_voz="Calcula el límite de tres equis cuadrado más cinco sobre dos equis cuadrado menos uno.",
            enunciado_destacar=[],
            datos=[],
            pasos=[
                PasoIA(
                    nota="Término dominante",
                    tex=r"\lim_{x\to\infty} \frac{3x^2}{2x^2} = \frac{3}{2}",
                    voz="Conserva el término de mayor grado arriba y abajo.",
                    destacar=[],
                    dibujo="",
                )
            ],
            resultado_tex=r"\frac{3}{2}",
            resultado_voz="El límite vale tres medios.",
            verificacion_texto="",
            reto_texto="",
            supuestos=[],
            metadatos=MetadatosIA(
                titulo="Límites al infinito",
                descripcion="Método del término dominante",
                hashtags=["#calculo1", "#limites"],
            ),
        )
        salida = a_guion(ia)
        self.assertEqual(salida["enunciado"]["tex"], r"\lim_{x\to\infty} \frac{3x^2 + 5}{2x^2 - 1}")


if __name__ == "__main__":
    unittest.main()
