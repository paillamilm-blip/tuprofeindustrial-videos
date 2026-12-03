import unittest

from tpi_videos import escena as esc

try:
    from manim import DOWN, FadeIn, FadeOut, Square, rate_functions  # noqa: F401
except ModuleNotFoundError:  # Manim no está instalado en este equipo: esto se prueba en CI
    FadeIn = FadeOut = Square = None


class _Rodaje:
    """La escena justo para mirar `escena._con_pendientes`: registra lo que se junta en un play."""

    _con_pendientes = esc.VideoEjercicio._con_pendientes

    def __init__(self):
        self._pendientes = []
        self.plays = []

    def play(self, *animaciones, run_time):
        self.plays.append((list(animaciones), run_time))


@unittest.skipIf(Square is None, "manim no está instalado")
class SalidaAdelantadaTest(unittest.TestCase):
    """El bloque viejo se desvanecía a la vez que llegaba el nuevo: un cuadro con dos ejes y dos rótulos.

    Se arregla adelantando la salida dentro del mismo play. Si en cambio se le agregan segundos al
    play, la voz se desincroniza, así que el test también fija que no se roba tiempo.
    """

    def _rodaje(self, pendientes):
        r = _Rodaje()
        r._pendientes = pendientes
        return r

    def test_la_salida_sucia_el_play_antes_de_que_llegue_lo_nuevo(self):
        saliendo = FadeOut(Square())
        r = self._rodaje([saliendo])
        r._con_pendientes(FadeIn(Square(), shift=DOWN * 0.2), run_time=0.5)
        ritmo = saliendo.get_rate_func()
        self.assertAlmostEqual(ritmo(esc.SALIDA_ADELANTADA), 1.0, places=6)
        self.assertLess(ritmo(esc.SALIDA_ADELANTADA / 2), 0.6, "la salida se hace de golpe, no se desvanece")

    def test_un_play_y_el_mismo_run_time_la_voz_no_se_mueve(self):
        r = self._rodaje([FadeOut(Square())])
        r._con_pendientes(FadeIn(Square()), run_time=0.5)
        self.assertEqual(len(r.plays), 1)
        animaciones, run_time = r.plays[0]
        self.assertEqual(run_time, 0.5)
        self.assertEqual(len(animaciones), 2, "la salida y la entrada siguen en el mismo play")

    def test_solo_se_apura_la_salida_la_entrada_mantiene_su_fundido(self):
        entrando = FadeIn(Square())
        r = self._rodaje([entrando])
        r._con_pendientes(run_time=0.5)
        ritmo = entrando.get_rate_func()
        for t in (0.25, 0.5, 0.75):
            self.assertAlmostEqual(ritmo(t), rate_functions.smooth(t), places=6)

    def test_sin_pendientes_sigue_juntando_todo_en_un_play(self):
        r = self._rodaje([])
        r._con_pendientes(FadeIn(Square()), run_time=0.4)
        self.assertEqual(len(r.plays), 1)
        self.assertEqual(len(r.plays[0][0]), 1)

    def test_la_lista_pendientes_queda_vacia(self):
        r = self._rodaje([FadeOut(Square()), FadeIn(Square())])
        r._con_pendientes(run_time=0.5)
        self.assertEqual(r._pendientes, [])


if __name__ == "__main__":
    unittest.main()
