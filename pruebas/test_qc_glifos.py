"""El QC avisa de los caracteres que la tipografía no puede imprimir, antes de gastar un render.

El defecto que esto cierra: el aviso de emoji (`PATRON_EMOJI`) sólo cubre el rango gráfico de Unicode, así que
una α o un ⊥ escritos en el guion se borraban en silencio: la lámina salía con «= 30°» en lugar de «α = 30°» y
nadie lo veía hasta tener el video en la mano. Aquí se mide carácter por carácter contra la Montserrat con que
realmente se dibuja, descontando los símbolos que el saneador ya sabe sustituir (✗ → ×, θ → theta).
"""

import unittest

from pruebas.datos_didacticos import datos_base, datos_concepto
from tpi_videos.carrusel import _fuentes, glifos_perdidos
from tpi_videos.guion import Guion
from tpi_videos.revision import revisar

try:
    from PIL import ImageFont

    ImageFont.truetype(_fuentes()["black"], 20)
    SIN_FUENTES = False
except (ImportError, OSError, IOError):
    SIN_FUENTES = True


@unittest.skipIf(SIN_FUENTES, "Montserrat no disponible")
class GlifosPerdidosTest(unittest.TestCase):
    def test_lo_que_la_tipografia_si_tiene_no_se_reporta(self):
        self.assertEqual(glifos_perdidos("Δ = b² − 4ac · x₁ ≈ 30°"), [])

    def test_la_letra_griega_sin_sustituto_se_reporta(self):
        self.assertEqual(glifos_perdidos("α = 30°"), ["α"])

    def test_el_simbolo_que_el_saneador_sustituye_no_se_pierde(self):
        # ✗ no está en Montserrat, pero el motor la cambia por ×, que sí está: la lámina se ve igual.
        self.assertEqual(glifos_perdidos("✗ Error típico ✓"), [])
        self.assertEqual(glifos_perdidos("θ = 30°"), [])
        self.assertEqual(glifos_perdidos("n(A ∪ B), σx = 90 MPa, ζ = 0,2"), [])

    def test_los_exponentes_que_el_motor_pasa_a_calculadora_no_se_pierden(self):
        # ⁻, ˣ y ₙ no tienen glifo, pero la racha completa se reescribe en ASCII («2^-3»): se ve, no se borra.
        self.assertEqual(glifos_perdidos("¿Por qué 2⁻³ = 1/8?"), [])
        self.assertEqual(glifos_perdidos("la curva 2ˣ sube"), [])
        self.assertEqual(glifos_perdidos("el término aₙ crece"), [])

    def test_los_simbolos_de_geometria_se_pierden(self):
        self.assertEqual(glifos_perdidos("∠A = 90°, rectas ⊥"), ["∠", "⊥"])

    def test_un_emoji_se_reporta_como_lo_que_desaparece(self):
        self.assertEqual(glifos_perdidos("GUARDA 📌 ESTO"), ["📌"])


@unittest.skipIf(SIN_FUENTES, "Montserrat no disponible")
class SemaforoTest(unittest.TestCase):
    def _avisos(self, guion, seccion):
        return [(a.nivel, a.mensaje) for a in revisar(guion, "Sígueme").avisos if a.donde == seccion]

    def test_la_alpha_del_enunciado_avisa(self):
        datos = datos_base()
        datos["enunciado"] = {"texto": "¿Cuánto vale α en el triángulo?", "voz": "¿Cuánto vale alfa?"}
        avisos = [m for _, m in self._avisos(Guion.model_validate(datos), "enunciado")]
        self.assertTrue([m for m in avisos if "α" in m], avisos)

    def test_un_guion_limpio_no_avisa_glifos(self):
        avisos = revisar(Guion.model_validate(datos_base()), "Sígueme").avisos
        self.assertEqual([a for a in avisos if "tipografía" in a.mensaje], [])

    def test_lo_que_el_motor_sabe_sustituir_no_avisa(self):
        datos = datos_concepto()
        datos["resultado"] = {"texto": "✗ Error típico ✓ Correcto", "voz": "Ese es el error típico."}
        avisos = [m for _, m in self._avisos(Guion.model_validate(datos), "resultado")]
        self.assertEqual([m for m in avisos if "tipografía" in m], [])

    def test_el_emoji_solo_se_avisa_una_vez(self):
        # El aviso de emoji ya existe y manda: subirle encima un aviso de tipografía duplicaría el mensaje.
        datos = datos_concepto()
        datos["resultado"] = {"texto": "Crecen distinto 🤯", "voz": "Crecen de otra manera."}
        avisos = [m for _, m in self._avisos(Guion.model_validate(datos), "resultado")]
        self.assertEqual(len([m for m in avisos if "emoji" in m]), 1)
        self.assertEqual([m for m in avisos if "tipografía" in m], [])

    def test_avisa_del_simbolo_que_no_esta_en_el_catalogo_de_emoji(self):
        datos = datos_base()
        datos["gancho"] = {"texto": "Dos rectas perpendiculares: ⊥", "voz": "Dos rectas perpendiculares."}
        avisos = [m for _, m in self._avisos(Guion.model_validate(datos), "gancho")]
        self.assertTrue([m for m in avisos if "⊥" in m], avisos)


if __name__ == "__main__":
    unittest.main()
