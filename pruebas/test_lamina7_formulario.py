"""La lámina 7 del carrusel se arma con el guion que se está publicando, no con la unidad pasada.

El defecto que esto cierra: la lámina «FORMULARIO OFICIAL» traía cuatro fórmulas fijas de la parábola y
las recortaba a 26 y 30 caracteres, así que un carrusel de porcentajes terminaba con «Vértice de la
Parábola» y un «Escalamiento de Me». Aquí se prueba la derivación pura (título, fórmula, aviso) y el
ajuste por palabras, que es lo que decide qué se ve en la lámina.
"""

import unittest

from tpi_videos.carrusel import FORMULARIO_FIJO, _ajustar, _limpiar_tex, _linea_aviso, formulario_de_guion
from tpi_videos.guion import Guion


def guion_de(*pasos, **extra):
    datos = {
        "titulo": "El truco mental del porcentaje",
        "materia": "matematica",
        "red": "instagram",
        "gancho": {"texto": "Nadie te enseñó esto", "voz": "Nadie te enseñó esto."},
        "enunciado": {"texto": "15 % de 80.", "voz": "Quince por ciento de ochenta."},
        "pasos": list(pasos),
        "resultado": {"tex": "12", "voz": "Doce."},
    }
    datos.update(extra)
    return Guion.model_validate(datos)


def paso(nota, tex, **extra):
    datos = {"nota": nota, "tex": tex, "voz": f"Se calcula {nota.lower()} con su fórmula correspondiente."}
    datos.update(extra)
    return datos


class FormularioDeGuionTest(unittest.TestCase):
    def test_las_tarjetas_salen_del_guion(self):
        g = guion_de(
            paso("Porcentaje como fracción", "15\\% = 0{,}15"),
            paso("Base por razón", "80 \\cdot 0{,}15 = 12"),
        )
        tarjetas = formulario_de_guion(g)
        self.assertEqual([t[0] for t in tarjetas], ["Porcentaje como fracción", "Base por razón"])
        self.assertEqual(tarjetas[1][1], _limpiar_tex("80 \\cdot 0{,}15 = 12"))

    def test_no_asoma_la_unidad_de_otro_video(self):
        g = guion_de(paso("Porcentaje como fracción", "15\\% = 0{,}15"))
        titulo, formula, _ = formulario_de_guion(g)[0]
        self.assertNotIn("Parábola", titulo + formula)

    def test_un_paso_sin_formula_no_hace_tarjeta(self):
        g = guion_de(paso("Se lee el dato", "15\\% = 0{,}15"), {"nota": "Solo hablado", "voz": "Se lee el enunciado."})
        self.assertEqual(len(formulario_de_guion(g)), 1)

    def test_a_lo_sumo_cuatro_tarjetas(self):
        g = guion_de(*[paso(f"Paso {i}", f"x_{i} = {i}") for i in range(1, 7)])
        self.assertEqual(len(formulario_de_guion(g)), 4)

    def test_la_formula_no_se_corta_a_26_caracteres(self):
        tex = "\\text{Lados} \\times k \\quad \\text{Área} \\times k^2 \\quad \\text{Vol} \\times k^3"
        g = guion_de(paso("Escalamiento de medidas", tex))
        esperado = _limpiar_tex(tex)
        self.assertGreater(len(esperado), 26)
        self.assertEqual(formulario_de_guion(g)[0][1], esperado)

    def test_lo_que_se_destaca_no_es_un_aviso_para_el_lector(self):
        # «destacar» es un término de la fórmula (para el video), no una frase: en la lámina salía
        # «50\% \cdot 16» crudo, duplicando lo que ya dice la tarjeta.
        g = guion_de(paso("Punto medio", "M = \\frac{x_1 + x_2}{2}", destacar=["x_1", "x_2"]))
        self.assertEqual(formulario_de_guion(g)[0][2], "")

    def test_un_hueco_de_latex_no_dice_su_nombre(self):
        g = guion_de(paso("Separamos los dígitos", "32 \\times 11 = 3 \\ \\square \\ 2"))
        formula = formulario_de_guion(g)[0][1]
        self.assertNotIn("square", formula)
        self.assertIn("□", formula)

    def test_el_error_tipico_queda_marcado(self):
        g = guion_de(paso("Sumar porcentajes", "20\\% + 10\\% = 30\\%", error=True))
        self.assertIn("error", formulario_de_guion(g)[0][2].lower())

    def test_un_aviso_vacio_no_deja_un_vieto_suelt(self):
        # Desde que «destacar» dejó de prestarse como aviso, casi todas las tarjetas llegan con la nota
        # vacía y en la lámina quedaba impreso solo el punto de la viñeta: ruido en una lámina para guardar.
        self.assertEqual(_linea_aviso(""), "")
        self.assertEqual(_linea_aviso("✗ Error típico"), "• ✗ Error típico")

    def test_sin_formula_el_carrusel_no_se_queda_vacio(self):
        g = guion_de({"nota": "Todo hablado", "voz": "Se explica con palabras, sin fórmula alguna."})
        self.assertEqual(formulario_de_guion(g), list(FORMULARIO_FIJO))

    def test_la_grilla_fija_sigue_viva_como_respaldo(self):
        self.assertEqual(len(FORMULARIO_FIJO), 4)
        self.assertTrue(any("Vértice" in t[0] for t in FORMULARIO_FIJO))


class AjustarTest(unittest.TestCase):
    def setUp(self):
        try:
            from PIL import Image, ImageDraw, ImageFont

            from tpi_videos.carrusel import _fuentes
        except ModuleNotFoundError:
            self.skipTest("PIL no instalado")
        self.d = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
        self.fuente = ImageFont.truetype(_fuentes()["black"], 22)

    def test_un_texto_corto_cabe_en_una_linea(self):
        self.assertEqual(_ajustar(self.d, "x = 2", self.fuente, 400), ["x = 2"])

    def test_se_parte_por_espacios_y_no_por_letras(self):
        texto = "Área × k² · Volumen × k³ · Lado × k"
        lineas = _ajustar(self.d, texto, self.fuente, 120)
        self.assertGreater(len(lineas), 1)
        self.assertEqual(" ".join(lineas), texto)
        for linea in lineas:
            self.assertLessEqual(self.d.textlength(linea, font=self.fuente), 120)

    def test_una_palabra_mas_ancha_que_la_tarjeta_no_desaparece(self):
        linea = "anticonstitucionalisimamente"
        self.assertEqual(_ajustar(self.d, linea, self.fuente, 40), [linea])

    def test_texto_vacio_no_devuelve_lineas(self):
        self.assertEqual(_ajustar(self.d, "", self.fuente, 400), [])


if __name__ == "__main__":
    unittest.main()
