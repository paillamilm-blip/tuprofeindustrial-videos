import unittest

from tpi_videos import componentes as c
from tpi_videos.entorno import latex_disponible
from tpi_videos.temas import Tema

LATEX = all(latex_disponible())  # macOS/Windows en CI no traen TeX: lo que dibuja fórmulas se salta


@unittest.skipUnless(LATEX, "LaTeX no está instalado")
class PanelPersistenteTest(unittest.TestCase):
    def setUp(self):
        self.token = c.usar_estilo(Tema(nombre="prueba"))

    def tearDown(self):
        c.restablecer_estilo(self.token)

    def _panel(self, cerrados):
        return c.panel_persistente(4, cerrados, ["#FFC72C"], 6.0, "#141A24", "#2A3444")

    def test_sin_formula_cerrada_no_hay_panel(self):
        """En el gancho el panel decía «paso 1 de 4» sobre una tarjeta vacía: 1,6 de cuadro regalado."""
        self.assertIsNone(self._panel([]))

    def test_acumula_sin_resetear(self):
        uno = self._panel(["a"])
        dos = self._panel(["a", "b"])
        self.assertIn("paso 3 de 4", dos[1][0].original_text)
        self.assertGreaterEqual(len(dos[1][2]), len(uno[1][2]))

    def test_mini_formulas_tope_tres(self):
        panel = self._panel(["a", "b", "c", "d"])
        self.assertEqual(len(panel[1][2]), 3)

    def test_paso_hablado_avanza_sin_agregar_formula(self):
        panel = c.panel_persistente(4, ["a"], ["#FFC72C"], 6.0, "#141A24", "#2A3444", completados=2)
        self.assertIn("paso 3 de 4", panel[1][0].original_text)
        self.assertEqual(len(panel[1][2]), 1)
        self.assertAlmostEqual(panel[1][1][1].width / panel[1][1][0].width, 0.5)

    def test_ultimo_paso_conserva_su_color_al_completarse(self):
        panel = c.panel_persistente(
            3, ["a", "b", "c"], ["#FFC72C", "#38BDF8", "#A78BFA", "#22C55E"],
            6.0, "#141A24", "#2A3444",
        )
        self.assertEqual(panel[1][0].get_color().to_hex(), "#A78BFA")
        self.assertEqual(panel[1][1][1].get_fill_color().to_hex(), "#A78BFA")

    def test_con_alto_maximo_el_panel_nunca_crece_ni_se_achica(self):
        """Antes, cada fórmula cerrada lo hacía más alto y la escena lo achicaba entero: ilegible."""
        tope = 1.6
        paneles = [
            c.panel_persistente(4, cerrados, ["#FFC72C"], 6.0, "#141A24", "#2A3444", alto_max=tope)
            for cerrados in (["x = 1"], ["x = 1", "y = 2"], ["x = 1", "y = 2", "z = 3"])
        ]
        for panel in paneles:
            self.assertLessEqual(panel.height, tope + 1e-6)
            self.assertAlmostEqual(panel.width, paneles[0].width, places=3)
        # la recién cerrada es la que se queda cuando no caben todas
        ultima = paneles[-1][1][2]
        self.assertGreaterEqual(len(ultima), 1)
        self.assertIn("z", ultima[-1].tex_string)

    def test_una_formula_alta_entra_achicada_y_el_panel_no_crece(self):
        alta = r"\frac{\frac{a}{b}}{\frac{c}{d}} = \frac{ad}{bc}"
        panel = c.panel_persistente(3, [alta], ["#FFC72C"], 6.0, "#141A24", "#2A3444", alto_max=1.6)
        self.assertLessEqual(panel.height, 1.6 + 1e-6)
        self.assertEqual(len(panel[1][2]), 1)  # la recién cerrada sigue ahí: el cursor la necesita

    def test_barra_crece_con_pasos(self):
        vacio = c.panel_persistente(
            4, ["a"], ["#FFC72C"], 6.0, "#141A24", "#2A3444", completados=0
        )
        lleno = c.panel_persistente(
            4, ["a", "b"], ["#FFC72C"], 6.0, "#141A24", "#2A3444", completados=2
        )
        self.assertGreater(lleno[1][1][1].width, vacio[1][1][1].width)


if __name__ == "__main__":
    unittest.main()