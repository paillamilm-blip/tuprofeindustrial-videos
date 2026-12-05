import unittest

from manim import Rectangle, VGroup
from tpi_videos import componentes as c
from tpi_videos.config import Marca
from tpi_videos.entorno import latex_disponible, registrar_fuentes
from tpi_videos.render import subtitulos_de
from tpi_videos.temas import Tema, cargar_tema

LATEX = all(latex_disponible())  # macOS/Windows en CI no traen TeX: lo que dibuja fórmulas se salta


class HistorialLegibleTest(unittest.TestCase):
    """El recuerdo del paso anterior tiene que leerse en un celular, no ser una mancha."""

    def test_la_linea_de_historial_se_achica_y_se_atenua(self):
        original = VGroup(Rectangle(width=4.0, height=1.0))
        recuerdo = c.linea_de_historial(original, ya_reducida=False)
        self.assertAlmostEqual(recuerdo.width, 4.0 * c.ESCALA_HISTORIAL, places=4)
        self.assertAlmostEqual(recuerdo[0].get_fill_opacity(), c.OPACIDAD_HISTORIAL, places=4)

    def test_una_linea_ya_achicada_no_se_achica_dos_veces(self):
        original = VGroup(Rectangle(width=4.0, height=1.0))
        primera = c.linea_de_historial(original, ya_reducida=False)
        segunda = c.linea_de_historial(primera, ya_reducida=True)
        self.assertAlmostEqual(segunda.width, primera.width, places=4)

    def test_el_recuerdo_no_desaparece_detras_del_paso_nuevo(self):
        self.assertGreaterEqual(c.OPACIDAD_HISTORIAL, 0.40)
        self.assertGreaterEqual(c.ESCALA_HISTORIAL, 0.66)


@unittest.skipUnless(LATEX, "LaTeX no está instalado")
class PanelLegibleTest(unittest.TestCase):
    def setUp(self):
        self.assertTrue(
            registrar_fuentes(),
            "No se pudieron registrar las fuentes incluidas (Montserrat): Pango mediría con otra "
            "fuente y las alturas del panel no serían comparables.",
        )  # sin Montserrat, Pango sustituye y las alturas medidas mintieron
        self.token = c.usar_estilo(Tema(nombre="prueba"))

    def tearDown(self):
        c.restablecer_estilo(self.token)

    def _panel(self, cerrados, **kwargs):
        return c.panel_persistente(
            3, cerrados, ["#FFC72C"], 6.0, "#141A24", "#2A3444", alto_max=1.6, **kwargs
        )

    def test_la_mini_formula_del_panel_se_lee_en_el_celular(self):
        """Con 22 pt la fórmula del panel medía 0,155: ilegible a la altura del pulgar."""
        panel = self._panel(["x = 1"])
        self.assertGreater(panel[1][2][0].height, 0.17)

    def test_el_contador_del_panel_se_lee_en_el_celular(self):
        """El «paso 2 de 3» a 16 pt era lo primero que se perdía al achicar el video."""
        panel = self._panel(["x = 1"])
        self.assertGreater(panel[1][0].height, 0.23)

    def test_dos_mini_formulas_legibles_caben_en_la_banda(self):
        """Hoy la banda de 1,6 gasta su mitad en margen y contador: de 3 fórmulas entraba 1."""
        panel = self._panel(["x = 1", "y = 2"])
        self.assertLessEqual(panel.height, 1.6 + 1e-6)
        self.assertEqual(len(panel[1][2]), 2)
        for mini in panel[1][2]:
            self.assertGreater(mini.height, 0.17)

    def test_tres_mini_formulas_no_achican_a_nada(self):
        panel = self._panel(["x = 1", "y = 2", "z = 3"])
        self.assertLessEqual(panel.height, 1.6 + 1e-6)
        for mini in panel[1][2]:
            self.assertGreater(mini.height, 0.17)


@unittest.skipUnless(LATEX, "LaTeX no está instalado")
class BandaPanelTest(unittest.TestCase):
    """La banda de 1,6 se eligió con «x = 1»; con las fórmulas reales de un reel entraba una sola."""

    LARGAS = [
        r"(-x)^4 - 4(-x)^2 = x^4 - 4x^2 = f(x)",
        r"(-x)^3 - 3(-x) = -(x^3 - 3x) = -g(x)",
    ]

    def setUp(self):
        self.assertTrue(
            registrar_fuentes(),
            "No se pudieron registrar las fuentes incluidas (Montserrat): Pango mediría con otra "
            "fuente y las alturas del panel no serían comparables.",
        )
        self.tema = cargar_tema("consola_pasos", Marca())
        self.token = c.usar_estilo(self.tema)

    def tearDown(self):
        c.restablecer_estilo(self.token)

    def _panel(self, banda):
        return c.panel_persistente(
            3,
            self.LARGAS,
            ["#38BDF8"],
            c.ancho_util_de(self.tema),
            self.tema.colores.panel,
            self.tema.colores.borde,
            completados=2,
            alto_max=banda,
        )

    def test_con_1_6_una_sola_formula_larga_cabe(self):
        self.assertEqual(len(self._panel(1.6)[1][2]), 1)

    def test_dos_formulas_largas_legibles_caben_en_la_banda(self):
        panel = self._panel(1.9)
        self.assertEqual(len(panel[1][2]), 2)
        self.assertLessEqual(panel.height, 1.9 + 1e-6)
        for mini in panel[1][2]:
            self.assertGreater(mini.height, 0.17)

    def test_los_tres_estilos_con_panel_dejan_banda_de_1_6(self):
        for clave in ("consola_pasos", "consola_error", "consola_reto"):
            with self.subTest(estilo=clave):
                tema = cargar_tema(clave, Marca())
                self.assertAlmostEqual(tema.layout.banda_panel, 1.9, places=6)
                # El subtítulo tiene que bajar tanto como crece la banda, o la tarjeta lo tapa.
                self.assertAlmostEqual(
                    subtitulos_de(tema).posicion_y,
                    tema.subtitulos.posicion_y - 1.9 / 16.0,
                    places=4,
                )

    def test_un_tema_propio_sin_banda_declarada_reserva_la_misma_banda(self):
        """Un tema creado en Ajustes con `panel: true` no declara banda: tiene que heredar 1,9."""
        tema = Tema(nombre="mio", gramatica={"panel": True}, subtitulos={"posicion_y": 0.82})
        self.assertEqual(tema.layout.banda_panel, 0.0)
        self.assertAlmostEqual(subtitulos_de(tema).posicion_y, 0.82 - 1.9 / 16.0, places=4)


if __name__ == "__main__":
    unittest.main()

