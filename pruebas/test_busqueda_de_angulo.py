"""La búsqueda de ángulo: el motor de «optimización en vivo» de la pareja 1.

Nada de esto dibuja. Lo que se prueba es que la secuencia de intentos que se ve en pantalla sale de la
misma cuenta que usa el reel de Instagram de la pareja, de que se detiene con una regla que se puede
explicar, y de que el porcentaje que se lee es la distancia que falta, no un número decorativo.
"""

import unittest

from tpi_videos.simulacion import buscar_angulo
from tpi_videos.visuales import analizar_proyectil

VELOCIDAD = "24 m/s"
BLANCO = 55.0


class BusquedaAnguloTest(unittest.TestCase):
    def test_se_detiene_en_el_primer_angulo_que_llega_al_blanco(self):
        """De a un grado hacia arriba, y para en cuanto la bola alcanza el blanco: 12° a 35° = 24 intentos."""
        busqueda = buscar_angulo(VELOCIDAD, BLANCO, desde=12)
        self.assertEqual(len(busqueda.intentos), 24)
        self.assertAlmostEqual(busqueda.solucion.angulo, 35.0)
        self.assertGreaterEqual(busqueda.solucion.alcance, BLANCO)
        self.assertLess(busqueda.intentos[-2].alcance, BLANCO)
        self.assertTrue(busqueda.en_blanco)
        # el gancho del video: el ángulo del alcance máximo NO es el que da en un punto fijo
        self.assertGreater(analizar_proyectil(VELOCIDAD, 45.0).alcance, BLANCO)
        self.assertNotAlmostEqual(busqueda.solucion.angulo, 45.0)

    def test_cada_intento_usa_la_misma_cuenta_que_el_reel_de_instagram(self):
        """Un solo origen del número: lo que muestra el TikTok tiene que ser igual al alcance del reel par."""
        for intento in buscar_angulo(VELOCIDAD, BLANCO, desde=12).intentos:
            self.assertEqual(
                intento.alcance, analizar_proyectil(VELOCIDAD, intento.angulo).alcance, f"{intento.angulo}°"
            )

    def test_el_porcentaje_que_se_lee_es_la_distancia_que_falta(self):
        busqueda = buscar_angulo(VELOCIDAD, BLANCO, desde=12)
        for intento in busqueda.intentos:
            self.assertAlmostEqual(intento.desvio, abs(intento.alcance - BLANCO) / BLANCO * 100.0, places=9)
        faltantes = [i.desvio for i in busqueda.intentos if i.alcance < BLANCO]
        self.assertTrue(all(a > b for a, b in zip(faltantes, faltantes[1:])), faltantes)

    def test_el_paso_mas_fino_da_mas_intentos_y_la_misma_solucion(self):
        media = buscar_angulo(VELOCIDAD, BLANCO, desde=12, paso=0.5)
        self.assertEqual(len(media.intentos), 47)
        self.assertAlmostEqual(media.solucion.angulo, 35.0)

    def test_un_blanco_inalcanzable_dice_cual_es_el_maximo(self):
        """Si el blanco pasa el alcance máximo, el guion tiene que leer el techo real, no un fallo mudo."""
        with self.assertRaisesRegex(ValueError, "58,8"):
            buscar_angulo(VELOCIDAD, 70.0, desde=12)

    def test_un_techo_demasiado_bajo_dice_hasta_donde_llego(self):
        """Con `hasta` 30° la búsqueda nunca llega: el aviso dice lo mejor que obtuvo, no «no encontró»."""
        with self.assertRaisesRegex(ValueError, "50,9"):
            buscar_angulo(VELOCIDAD, BLANCO, desde=12, hasta=30)

    def test_arrancar_despues_del_blanco_da_en_el_primer_intento(self):
        """Con 36° la bola ya se pasó: la búsqueda no finge intentos que no hizo."""
        busqueda = buscar_angulo(VELOCIDAD, BLANCO, desde=36)
        self.assertEqual(len(busqueda.intentos), 1)
        self.assertTrue(busqueda.en_blanco)

    def test_cada_intento_trae_su_altura_para_poder_dibujar_el_arco(self):
        """El dibujo no hace física: con el alcance y la altura le alcanza para trazar la parábola."""
        for intento in buscar_angulo(VELOCIDAD, BLANCO, desde=12).intentos:
            vuelo = analizar_proyectil(VELOCIDAD, intento.angulo)
            with self.subTest(angulo=intento.angulo):
                self.assertEqual(intento.altura, vuelo.altura)
                self.assertGreater(intento.altura, 0.0)
                self.assertLess(intento.altura, intento.alcance)  # un tiro raso, no una torre

    def test_la_busqueda_dice_en_que_unidad_esta_el_blanco(self):
        """El rótulo «faltan 12 m» sale de acá: la unidad la escribe el motor, no el guion."""
        self.assertEqual(buscar_angulo(VELOCIDAD, BLANCO, desde=12).unidad, "m")

    def test_el_blanco_y_el_arranque_tienen_que_ser_coherentes(self):
        for kwargs in (
            {"velocidad": VELOCIDAD, "blanco": 0.0, "desde": 12},
            {"velocidad": VELOCIDAD, "blanco": -55.0, "desde": 12},
            {"velocidad": VELOCIDAD, "blanco": BLANCO, "desde": 0},
            {"velocidad": VELOCIDAD, "blanco": BLANCO, "desde": 46},
            {"velocidad": VELOCIDAD, "blanco": BLANCO, "desde": 30, "hasta": 20},
        ):
            with self.subTest(**kwargs), self.assertRaises(ValueError):
                buscar_angulo(**kwargs)


if __name__ == "__main__":
    unittest.main()
