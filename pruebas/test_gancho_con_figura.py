"""El gancho que declara una figura tiene dónde verla: la pregunta cede letra, nunca el dibujo.

En la trilogía el gancho pide su hexágono y sale con una banda de 0,36 de alta: la pregunta a tamaño
completo y la fórmula se comen la zona y la figura queda aplastada bajo la letra. La regla es la misma de
la lámina llena («cede la letra, nunca el encuadre»), pero acá cede contra un mínimo: la banda de la figura
no puede bajar de lo que necesita para leerse.
"""

import unittest

from tpi_videos.guion import Guion, Visual

try:
    import manim  # noqa: F401

    MANIM = True
except ImportError:  # el panel y las pruebas corren sin Manim
    MANIM = False

HEXAGONO = {
    "tipo": "poligono_regular",
    "lados": 6,
    "lado": "20 mm",
    "agujero": "10 mm",
    "agujero_en": [12, 0],
    "anotar": ["apotema", "centroide"],
}


def _datos(**gancho) -> dict:
    import sys
    from pathlib import Path

    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from pruebas.datos_didacticos import datos_base

    datos = datos_base()
    datos["tema"] = "consola_reto"
    datos["molde"] = "reto"
    datos["gancho"] = {
        "texto": "Ayer la apotema: hoy el centroide",
        "voz": "Ayer, la apotema. Hoy, el centroide: un agujero lo corre un milímetro.",
        "tex": r"a = 17{,}32\ \text{mm}",
        "visual": dict(HEXAGONO),
    }
    datos["gancho"].update(gancho)
    return datos


CONFIG_ESCENA = {
    "frame_width": 9,
    "frame_height": 16,
    # 540×960, no 90×90: el tamaño de una letra en unidades del mundo depende de los píxeles del cuadro,
    # y con un cuadro chico la pregunta siempre desborda la banda — la medición sale falsa.
    "pixel_height": 960,
    "pixel_width": 540,
    "frame_rate": 10,
    "skip_animations": True,
    "write_to_movie": False,
}  # fmt: skip


def _video(datos: dict, carpeta: str):
    """La escena completa construida de verdad (sin video): es la única forma de medir su banda."""
    import contextvars
    from pathlib import Path

    from manim import tempconfig

    from tpi_videos import escena
    from tpi_videos.config import Marca
    from tpi_videos.didactica import componer_tema
    from tpi_videos.temas import cargar_tema

    guion = Guion.model_validate(datos)
    tema = componer_tema(cargar_tema(guion.tema or "pizarra", Marca()), guion)
    opciones = escena.OpcionesEscena("silencio", "", "+0%", Path(carpeta) / "tiempo.json")
    video = escena.VideoEjercicio(guion, Marca(), tema, opciones)
    with tempconfig({**CONFIG_ESCENA, "media_dir": carpeta}):
        contextvars.copy_context().run(video.construct)
    return video


@unittest.skipUnless(MANIM, "manim no está instalado")
class RepartoDelGanchoTest(unittest.TestCase):
    """La banda de la figura se garantiza antes de que la pregunta ocupe lo que quiera."""

    TECHO, PISO, AIRE = 4.75, 0.5, 0.28

    def setUp(self):
        from tpi_videos.escena import ALTO_MINIMO_BANDA, piso_del_gancho

        # Import local: como atributo de clase, la función se enlazaría a self y recibiría la instancia.
        self.banda = ALTO_MINIMO_BANDA
        self.piso = staticmethod(piso_del_gancho)

    def test_un_gancho_alto_deja_a_su_figura_la_banda_minima(self):
        """Tres y medio de pregunta: si se le corre el fondo, la figura tiene dónde caer."""
        fondo = self.piso(
            3.5, techo_zona=self.TECHO, piso_zona=self.PISO, aire=self.AIRE, banda=self.banda
        )
        self.assertGreaterEqual(fondo - self.PISO - self.AIRE, self.banda - 1e-9)

    def test_un_gancho_corto_no_cede_nada_de_letra(self):
        """Si la banda ya es amplia, el fondo es el natural: no se achica lo que entra."""
        fondo = self.piso(
            1.0, techo_zona=self.TECHO, piso_zona=self.PISO, aire=self.AIRE, banda=self.banda
        )
        self.assertAlmostEqual(fondo, self.TECHO - 1.0 - 0.15, places=9)

    def test_la_banda_minima_alcanza_para_una_figura_legible(self):
        """Una banda de menos de un mundo no se dibuja: sale una manchita de cuarenta píxeles."""
        self.assertGreaterEqual(self.banda, 1.2)


@unittest.skipUnless(MANIM, "manim no está instalado")
class ElGanchoSueltaLaFormulaRepetidaTest(unittest.TestCase):
    """Con figura declarada, la fórmula que estampa el mismo número le devuelve su franja al dibujo."""

    def test_una_formula_repetida_no_se_construye(self):
        from tpi_videos.revision import formula_repetida_en_el_dibujo

        self.assertTrue(
            formula_repetida_en_el_dibujo(r"a = 17{,}32\ \text{mm}", Visual.model_validate(HEXAGONO))
        )

    def test_una_formula_con_cifra_nueva_se_queda(self):
        """El área no está anotada en la placa: sin esa línea el espectador pierde el dato."""
        from tpi_videos.revision import formula_repetida_en_el_dibujo

        self.assertFalse(
            formula_repetida_en_el_dibujo(r"A = 1039\ \text{mm}^2", Visual.model_validate(HEXAGONO))
        )

    def test_sin_figura_no_hay_nada_que_repetir(self):
        from tpi_videos.revision import formula_repetida_en_el_dibujo

        self.assertFalse(formula_repetida_en_el_dibujo(r"a = 17{,}32\ \text{mm}", None))

    def test_el_gancho_repetido_suelta_su_formula(self):
        from tempfile import TemporaryDirectory

        with TemporaryDirectory() as carpeta:
            video = _video(_datos(), carpeta)
            self.assertIsNone(video.formula_gancho, "la fórmula duplicada sigue comiéndose la banda")

    def test_soltar_la_formula_agrande_la_figura(self):
        """Lo que se cobra: la misma pregunta, con la placa un cuarto más alta que con la letra repetida."""
        from tempfile import TemporaryDirectory

        from tpi_videos.escena import ALTO_MINIMO_BANDA

        with TemporaryDirectory() as carpeta:
            suelta = float(_video(_datos(), carpeta).dibujo_gancho.mobs.height)
        with TemporaryDirectory() as carpeta:
            # El área no la anota la placa: esa línea sí se queda y la banda es la de antes.
            con_formula = float(
                _video(_datos(tex=r"A = 1039\ \text{mm}^2"), carpeta).dibujo_gancho.mobs.height
            )
        self.assertGreaterEqual(suelta, con_formula * 1.25)
        self.assertGreaterEqual(suelta, ALTO_MINIMO_BANDA + 0.4)

    def test_una_formula_que_aporta_algo_sigue_en_el_gancho(self):
        from tempfile import TemporaryDirectory

        with TemporaryDirectory() as carpeta:
            video = _video(_datos(tex=r"A = 1039\ \text{mm}^2"), carpeta)
            self.assertIsNotNone(video.formula_gancho)


@unittest.skipUnless(MANIM, "manim no está instalado")
class ElGanchoDibujaLoQueDeclaraTest(unittest.TestCase):
    """La escena completa (sin video): la figura del gancho se traza y ocupa su banda."""

    def test_el_gancho_traza_la_figura_que_declaro(self):
        from tempfile import TemporaryDirectory

        with TemporaryDirectory() as carpeta:
            video = _video(_datos(), carpeta)
            self.assertIsNotNone(video.dibujo_gancho, "el gancho no trazó la figura que declaró")

    def test_la_figura_del_gancho_tiene_banda_usable(self):
        from tempfile import TemporaryDirectory

        with TemporaryDirectory() as carpeta:
            video = _video(_datos(), carpeta)
            self.assertGreaterEqual(
                float(video.dibujo_gancho.mobs.height), 1.2, "la figura del gancho sale aplastada"
            )

    def test_sin_figura_el_gancho_sigue_como_antes(self):
        from tempfile import TemporaryDirectory

        with TemporaryDirectory() as carpeta:
            video = _video(_datos(visual=None), carpeta)
            self.assertIsNone(video.dibujo_gancho)


if __name__ == "__main__":
    unittest.main()
