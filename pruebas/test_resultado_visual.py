"""El resultado puede traer su propio dibujo: la respuesta se ve, no solo se lee.

La voz del bloque final afirma una cantidad sobre la figura («el centro se corre un milímetro»), y si
en ese cuadro solo hay una fórmula, el número se cree o no según la memoria del paso. El dibujo entra
debajo de la caja, y su banda se mide con la cámara ya acercada: en el resultado el encuadre no es el
de reposo, así que el filo del subtítulo sube más de lo que sube entre los pasos.
"""

import unittest
from pathlib import Path

import yaml

from tpi_videos.guion import Guion, a_yaml

try:
    import manim  # noqa: F401

    MANIM = True
except ImportError:  # el panel y las pruebas corren sin Manim
    MANIM = False

PLACA = {
    "tipo": "poligono_regular",
    "lados": 6,
    "lado": "20 mm",
    "agujero": "10 mm",
    "agujero_en": [12, 0],
    "anotar": ["centroide"],
}


def _datos(**resultado) -> dict:
    from pruebas.datos_didacticos import datos_base

    datos = datos_base()
    datos["resultado"].update(resultado)
    return datos


class ElGuionDeclaraElDibujoTest(unittest.TestCase):
    def test_el_resultado_acepta_un_dibujo(self):
        guion = Guion.model_validate(_datos(visual=dict(PLACA)))
        self.assertEqual(guion.resultado.visual.tipo, "poligono_regular")

    def test_sin_dibujo_el_resultado_no_inventa_ninguno(self):
        self.assertIsNone(Guion.model_validate(_datos()).resultado.visual)

    def test_reescribir_el_guion_no_le_borra_el_dibujo_del_resultado(self):
        """El editor reescribe el YAML: si el campo no se emite, el dibujo se pierde al guardar."""
        guion = Guion.model_validate(_datos(visual=dict(PLACA)))
        reescrito = Guion.model_validate(yaml.safe_load(a_yaml(guion.model_dump(exclude_none=True))))
        self.assertEqual(reescrito.resultado.visual.tipo, "poligono_regular")
        self.assertEqual(reescrito.resultado.visual.anotar, ["centroide"])

    def test_un_tipo_de_dibujo_inventado_se_rechaza_en_el_resultado(self):
        from pydantic import ValidationError

        with self.assertRaises(ValidationError) as ctx:
            Guion.model_validate(_datos(visual={"tipo": "tuerca_3d"}))
        self.assertIn("Input should be", str(ctx.exception), "se rechazó por campo extra, no por tipo")


class ElDibujoDelResultadoCuentaEnElQCTest(unittest.TestCase):
    def test_suma_su_tiempo_de_mirada(self):
        """El QC cobra cuántos segundos se mira cada dibujo: el de la respuesta también se mira."""
        from tpi_videos.revision import revisar

        sin = revisar(Guion.model_validate(_datos()), "Sígueme.").segundos
        con = revisar(Guion.model_validate(_datos(visual=dict(PLACA))), "Sígueme.").segundos
        self.assertGreater(con, sin)


@unittest.skipUnless(MANIM, "manim no está instalado")
class BandaDelDibujoTest(unittest.TestCase):
    """La caja arriba, el dibujo abajo, y ninguno de los dos se sale del papel ni se pisa."""

    from tpi_videos.escena import Paisaje

    PAISAJE = Paisaje(7.9, 0.0, 7.6)  # pizarra: el papel llega hasta ±7,9 y el cuadro mide 16 de alto
    ALTO_CUADRO = 16.0
    TECHO, PISO = 4.75, -2.4
    AIRE = 0.28
    ALTO_CAJA = 1.8
    ESCALA_REPOSO = 0.92

    def _reparto(self, escala: float, *, alto_caja: float = ALTO_CAJA, techo: float = TECHO):
        from tpi_videos.escena import reparto_del_resultado

        return reparto_del_resultado(
            self.PAISAJE,
            self.ALTO_CUADRO,
            escala,
            alto_caja=alto_caja,
            techo_zona=techo,
            piso_zona=self.PISO,
            aire=self.AIRE,
        )

    def test_la_caja_se_apoya_en_el_techo_y_el_dibujo_debajo(self):
        centro_caja, (centro_dibujo, alto_dibujo) = self._reparto(self.ESCALA_REPOSO)
        piso_de_la_caja = centro_caja - self.ALTO_CAJA / 2
        self.assertLessEqual(centro_dibujo + alto_dibujo / 2, piso_de_la_caja - self.AIRE + 1e-9)
        self.assertGreater(alto_dibujo, 0.0)

    def test_la_banda_nace_en_el_piso_de_la_caja_no_mas_arriba(self):
        """Un techo de fortuna dejaría el dibujo flotando sobre la fórmula: el hueco es el que hay."""
        techo = self.TECHO - 1.0
        _, (centro, alto) = self._reparto(self.ESCALA_REPOSO, techo=techo)
        self.assertAlmostEqual(centro + alto / 2, techo - self.ALTO_CAJA - self.AIRE, places=9)

    def test_acercar_la_camara_sube_el_piso_del_dibujo(self):
        """Con el golpe del resultado el encuadre es más cerrado: el subtítulo cubre más mundo."""
        _, (centro_lejos, alto_lejos) = self._reparto(self.ESCALA_REPOSO)
        _, (centro_cerca, alto_cerca) = self._reparto(0.68)
        self.assertGreater(centro_cerca - alto_cerca / 2, centro_lejos - alto_lejos / 2)
        self.assertLess(alto_cerca, alto_lejos)

    def test_el_dibujo_no_se_cuelga_del_borde_del_papel(self):
        _, (centro, alto) = self._reparto(0.68)
        borde = self.PAISAJE.centro_y - self.PAISAJE.medio_alto
        self.assertGreaterEqual(centro - alto / 2, borde - 1e-9)

    def test_sin_hueco_debajo_de_la_caja_no_queda_banda(self):
        """Caja que llena la zona: el alto sale en cero o negativo y el dibujo se salta, no se aplana."""
        _, (_, alto) = self._reparto(self.ESCALA_REPOSO, alto_caja=8.0)
        self.assertLessEqual(alto, 0.0)


@unittest.skipUnless(MANIM, "manim no está instalado")
class ElDibujoEnLaEscenaTest(unittest.TestCase):
    """La escena completa (sin video): el dibujo del resultado se arma y queda bajo su caja."""

    CONFIG = {
        "frame_width": 9,
        "frame_height": 16,
        "pixel_height": 90,
        "pixel_width": 90,
        "frame_rate": 10,
        "skip_animations": True,
        "write_to_movie": False,
    }  # fmt: skip

    def _video(self, datos, tema, carpeta):
        import contextvars

        from manim import tempconfig

        from tpi_videos import escena
        from tpi_videos.config import Marca

        guion = Guion.model_validate(datos)
        opciones = escena.OpcionesEscena("silencio", "", "+0%", Path(carpeta) / "tiempo.json")
        video = escena.VideoEjercicio(guion, Marca(), tema, opciones)
        with tempconfig({**self.CONFIG, "media_dir": carpeta}):
            contextvars.copy_context().run(video.construct)  # el estilo activo no se filtra
        return video

    def test_el_bloque_final_lleva_su_dibujo(self):
        from tempfile import TemporaryDirectory

        from tpi_videos.temas import Tema

        with TemporaryDirectory() as carpeta:
            video = self._video(_datos(visual=dict(PLACA)), Tema(nombre="T"), carpeta)
            self.assertIsNotNone(video.dibujo_resultado, "el resultado no dibujó nada")
            self.assertIn("centroide", video.dibujo_resultado.partes)
            self.assertGreater(len(video.dibujo_resultado.trazo), 1)

    def test_el_dibujo_queda_debajo_de_la_formula_sin_pisarla(self):
        from tempfile import TemporaryDirectory

        from tpi_videos.temas import Tema

        with TemporaryDirectory() as carpeta:
            video = self._video(_datos(visual=dict(PLACA)), Tema(nombre="T"), carpeta)
            caja = video.bloque_resultado[0]  # la cabeza y el recuadro de la fórmula, sin el dibujo
            self.assertLess(video.dibujo_resultado.mobs.get_top()[1], float(caja.get_bottom()[1]))

    def test_sin_dibujo_el_resultado_sigue_como_antes(self):
        from tempfile import TemporaryDirectory

        from tpi_videos.temas import Tema

        with TemporaryDirectory() as carpeta:
            video = self._video(_datos(), Tema(nombre="T"), carpeta)
            self.assertIsNone(video.dibujo_resultado)


if __name__ == "__main__":
    unittest.main()
