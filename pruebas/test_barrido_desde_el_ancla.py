"""El ancla del enunciado no puede afirmar que su barrido ya terminó (Lección 38).

Un ``grafico_funcion`` con ``movimiento: tangente`` no tiene reloj físico (``fisico=False``): el
planteo del ancla lo dejaba con ``pose_final`` en 1.0 y el paso 1, que toma ese dibujo como
anterior, creía que la tangente ya había recorrido el tramo. La plantaba en el borde y nunca barría,
así que el ``m = …`` en vivo solo mostraba los extremos mientras la voz hablaba de la pendiente.
"""

import unittest

try:
    import manim  # noqa: F401

    MANIM = True
except ImportError:  # el panel y las pruebas corren sin Manim
    MANIM = False

if MANIM:
    from manim import VGroup

    from tpi_videos.dibujos import Dibujo
    from tpi_videos.escena import ancla_en_arranque, hereda_el_recorrido


@unittest.skipUnless(MANIM, "manim no está instalado")
class AnclaSinRelojFisicoTest(unittest.TestCase):
    def _dibujo(self, posiciones: list[float], **extra) -> Dibujo:
        return Dibujo(mobs=VGroup(), vivo=posiciones.append, duracion=4.0, fisico=False, **extra)

    def test_se_planta_en_el_inicio_del_recorrido(self):
        posiciones: list[float] = []
        dib = self._dibujo(posiciones)
        ancla_en_arranque(dib)
        self.assertEqual(dib.pose_final, 0.0)
        self.assertEqual(posiciones[-1], 0.0)

    def test_el_paso_no_hereda_de_un_ancla_que_no_corrio(self):
        posiciones: list[float] = []
        ancla = self._dibujo(posiciones)
        ancla_en_arranque(ancla)
        paso = self._dibujo([])
        self.assertFalse(hereda_el_recorrido(ancla, paso))

    def test_un_recorrido_ya_corrido_si_se_hereda(self):
        """Si el barrido de verdad corrió, el paso siguiente no lo repite (no vuelve al principio)."""
        ancla = self._dibujo([])
        ancla.pose_final = 1.0
        self.assertTrue(hereda_el_recorrido(ancla, self._dibujo([])))

    def test_un_dibujo_sin_recorrido_conserva_su_pose_final(self):
        dib = Dibujo(mobs=VGroup())
        ancla_en_arranque(dib)
        self.assertEqual(dib.pose_final, 1.0)


@unittest.skipUnless(MANIM, "manim no está instalado")
class TramoDistintoTest(unittest.TestCase):
    """Cada tramo narrado es un recorrido nuevo: heredar el del paso anterior lo deja plano en el borde.

    El motor considera «el mismo dibujo» aunque cambie ``desde``/``hasta`` (son lo que el dibujo muestra,
    no lo que es), y está bien: la curva no se retraza. Lo que no puede heredarse es el barrido.
    """

    def _dibujo(self, recorrido: tuple) -> Dibujo:
        return Dibujo(
            mobs=VGroup(), vivo=lambda p: None, duracion=4.0, fisico=False, recorrido=recorrido
        )

    def test_el_dibujo_sabe_que_tramo_recorre(self):
        from tpi_videos.dibujos import ALTO_DIBUJO, dibujar_visual
        from tpi_videos.entorno import registrar_fuentes
        from tpi_videos.guion import Visual
        from tpi_videos.temas import ColoresTema

        registrar_fuentes()

        def tramo(desde: float, hasta: float) -> Dibujo:
            visual = Visual.model_validate(
                {
                    "tipo": "grafico_funcion",
                    "funcion": "-x**3 + 3*x",
                    "rango": [-2.2, 2.2],
                    "movimiento": "tangente",
                    "desde": desde,
                    "hasta": hasta,
                    "anotar": ["pendiente"],
                }
            )
            return dibujar_visual(visual, ColoresTema(), 7.6, ALTO_DIBUJO)

        self.assertIsNotNone(tramo(-2.2, -1.0).recorrido)
        self.assertNotEqual(tramo(-2.2, -1.0).recorrido, tramo(-1.0, 1.0).recorrido)

    def test_un_tramo_distinto_no_hereda_el_recorrido(self):
        previo = self._dibujo(("tangente", -2.2, -1.0))
        paso = self._dibujo(("tangente", -1.0, 1.0))
        self.assertFalse(hereda_el_recorrido(previo, paso))

    def test_el_mismo_tramo_no_se_vuelve_a_barrer(self):
        previo = self._dibujo(("tangente", -1.0, 1.0))
        paso = self._dibujo(("tangente", -1.0, 1.0))
        self.assertTrue(hereda_el_recorrido(previo, paso))


if __name__ == "__main__":
    unittest.main()