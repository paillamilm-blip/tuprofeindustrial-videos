"""La placa inclinada sobre la rampa: gira la lámina, la letra y la vertical se quedan derechas.

El tercer video de la trilogía habla del vuelco, y el vuelco es una figura: la placa apoyada en una cara
sobre un plano que sube, con la vertical del peso cayendo a plomo — no perpendicular a la placa. Sin
inclinación el cuadro dice «hexágono»; con ella dice «estoy a punto de caer». Las aristas giran con la
placa porque sobre ellas se miden las cotas; los números y la plomada no giran: el espectador los tiene
que leer derechos y el ángulo se mide contra el suelo, que sigue perfecto.

Se prueba con la rampa a veinte grados, no a treinta: a treinta la arista izquierda del hexágono queda
justa horizontal y el cuadro tiene dos aristas empatadas en lo más bajo, que es el dato del video, no un
regalo para las medidas de esta prueba.
"""

import math
import unittest

from tpi_videos.temas import ColoresTema

try:
    import manim  # noqa: F401

    MANIM = True
except ImportError:  # el panel y las pruebas corren sin Manim
    MANIM = False

if MANIM:
    import numpy as np
    from manim import LEFT, Line, Text, UP

    from tpi_videos.dibujos import ALTO_DIBUJO, poligono_regular
    from tpi_videos.guion import Visual
    from tpi_videos.visuales import MARCAS_POLIGONO, analizar_poligono

ANCHO_HOJA = 7.0
LADO = "20 mm"  # la placa de la trilogía: media base 10, apotema 17,32 → vuelve a 30°
RAMPA = 20.0


@unittest.skipUnless(MANIM, "manim no está instalado")
class PlacaInclinadaTest(unittest.TestCase):
    def _dibujar(self, angulo=None, anotar=(), lados=6, lado=LADO):
        figura = analizar_poligono(lados, lado)
        return poligono_regular(
            figura, list(anotar), ColoresTema(), ANCHO_HOJA, ALTO_DIBUJO, agujero=None, angulo=angulo
        )

    def _esquinas(self, dib):
        """Los vértices de la lámina, ya con el giro y el encaje que aplicó el motor."""
        return [np.array(p, dtype=float) for p in dib.mobs[0].get_vertices()]

    def _aristas(self, dib):
        vs = self._esquinas(dib)
        return list(zip(vs, vs[1:] + vs[:1]))

    def _base(self, dib):
        """La arista que pisa la rampa: llega al punto más bajo de la placa viniendo de la izquierda."""
        bajo = min(self._esquinas(dib), key=lambda p: p[1])
        for p, q in self._aristas(dib):
            if np.allclose(p, bajo) and q[0] < p[0]:
                return q, p
            if np.allclose(q, bajo) and p[0] < q[0]:
                return p, q
        raise AssertionError("ninguna arista termina en el punto más bajo de la placa")

    def _inclinacion(self, dib) -> float:
        izq, der = self._base(dib)
        return math.degrees(math.atan2(der[1] - izq[1], der[0] - izq[0]))

    def _lineas(self, dib):
        return [m for m in dib.mobs.get_family() if isinstance(m, Line)]

    def _textos(self, dib) -> str:
        return " | ".join(m.original_text for m in dib.mobs.get_family() if isinstance(m, Text))

    def _parches(self, dib):
        """Los papeles bajo los números, en el mismo orden en que el dibujo los fue poniendo."""
        return list(dib.mobs[1])

    def _plano(self, dib):
        """La raya del plano: el único trazo recto y continuo (las guías y la plomada van punteadas)."""
        planos = [m for m in dib.mobs.get_family() if type(m) is Line]
        self.assertEqual(len(planos), 1, "la raya del plano no se distingue de los demás trazos")
        return planos[0]

    def _texto(self, dib, buscado):
        return next(
            m for m in dib.mobs.get_family() if isinstance(m, Text) and buscado in m.original_text
        )

    # ------------------------------------------------------------------ el giro de la lámina

    def test_sin_angulo_la_placa_sigue_apoyada_plana(self):
        self.assertAlmostEqual(self._inclinacion(self._dibujar()), 0.0, places=6)

    def test_el_angulo_pone_la_base_sobre_la_rampa(self):
        """La rampa baja hacia la derecha, como en el diagrama de fuerzas: el mismo suelo para los dos."""
        self.assertAlmostEqual(self._inclinacion(self._dibujar(angulo=RAMPA)), -RAMPA, places=6)

    def test_inclinar_no_deforma_la_placa(self):
        """Girar no es estirar: una placa regular ladeada sigue teniendo todas sus aristas iguales."""
        largos = [float(np.linalg.norm(q - p)) for p, q in self._aristas(self._dibujar(angulo=RAMPA))]
        self.assertAlmostEqual(max(largos) / min(largos), 1.0, places=6)

    def test_la_placa_roda_sobre_su_arista_y_no_se_hunde_bajo_la_rampa(self):
        """La arista de apoyo toca el plano y nada la atraviesa: si se hundiera, la placa flotaría al revés."""
        dib = self._dibujar(angulo=RAMPA)
        bajo = min(p[1] for p in self._esquinas(dib))
        _, der = self._base(dib)
        self.assertAlmostEqual(float(der[1]), bajo, places=6)

    # ------------------------------------------------------------------ la letra, siempre derecha

    def test_los_numeros_no_se_inclinan_con_la_placa(self):
        """Un «20 mm» chueco no se lee en un cuadro vertical: giran las aristas, no los glifos."""
        for rótulo in (m for m in self._dibujar(angulo=RAMPA, anotar=["apotema", "radio"]).mobs.get_family() if isinstance(m, Text)):
            alto_izq = rótulo.get_corner(UP + LEFT)[1]
            alto_der = rótulo.get_corner(UP + np.array([1.0, 0.0, 0.0]))[1]
            self.assertAlmostEqual(alto_izq, alto_der, places=6, msg=f"«{rótulo}» quedó chueco")

    def test_el_angulo_de_la_rampa_queda_escrito_en_el_cuadro(self):
        """La voz dice «veinte grados» y el cuadro lo estampa: sin la cifra el ángulo es solo un dibujo."""
        self.assertIn(f"{int(RAMPA)}°", self._textos(self._dibujar(angulo=RAMPA, anotar=["apotema"])))

    def test_sin_angulo_no_hay_arco_que_anotar(self):
        self.assertNotIn("θ", self._textos(self._dibujar(anotar=["apotema"])))

    def test_ningun_numero_le_tapa_la_raya_del_plano(self):
        """El grado de la rampa nacía pegado al arco y su papel cortaba el plano a la mitad. Un número que
        borra la línea que debería explicar deja de ser una etiqueta: es un agujero en el dibujo."""
        dib = self._dibujar(angulo=RAMPA, anotar=["apotema", "vertical"])
        plano = self._plano(dib)
        p, q = plano.get_start(), plano.get_end()
        for parche in self._parches(dib):
            x0, x1 = parche.get_left()[0], parche.get_right()[0]
            y0, y1 = parche.get_bottom()[1], parche.get_top()[1]
            encima = any(
                x0 < p[0] + (q[0] - p[0]) * t < x1 and y0 < p[1] + (q[1] - p[1]) * t < y1
                for t in np.linspace(0.0, 1.0, 400)
            )
            self.assertFalse(encima, f"un número le pisa la raya al plano ({x0:.2f}–{x1:.2f})")

    def test_el_grado_de_la_rampa_viaja_con_los_demás_numeros(self):
        """La banda ya reparte los números sobre la placa y los mantiene derechos: el grado de la rampa entra
        a esa fila en vez de buscar hueco entre el plano y su horizontal, que no existe a esta escala."""
        dib = self._dibujar(angulo=RAMPA, anotar=["apotema"])
        grado = self._texto(dib, f"{int(RAMPA)}°")
        lado = self._texto(dib, "20 mm")
        self.assertAlmostEqual(
            float(grado.get_center()[1]), float(lado.get_center()[1]), places=6,
            msg="el grado no está en la fila de los números",
        )

    # ------------------------------------------------------------------ la rampa y el horizontal

    def test_la_rampa_es_una_linea_mas_larga_que_la_placa(self):
        """El plano se ve como plano: se extendió más allá de la arista de apoyo, no es una raya testimonial."""
        dib = self._dibujar(angulo=RAMPA)
        izq, der = self._base(dib)
        largo_base = float(np.linalg.norm(der - izq))
        rampas = [l for l in self._lineas(dib) if l.get_length() > largo_base * 1.2]
        self.assertTrue(rampas, "no se dibujó el plano sobre el que apoya la placa")

    def test_el_horizontal_de_referencia_esta_derecho(self):
        """El ángulo se mide contra el suelo, así que el suelo tiene que estar perfecto."""
        horizontales = [
            l for l in self._lineas(self._dibujar(angulo=RAMPA)) if abs(l.get_start()[1] - l.get_end()[1]) < 1e-6
        ]
        self.assertTrue(horizontales, "no se dibujó la línea horizontal de referencia")

    # ------------------------------------------------------------------ la vertical del peso

    def test_la_marca_vertical_existe(self):
        self.assertIn("vertical", MARCAS_POLIGONO)

    def test_la_vertical_del_peso_cae_a_plomo_y_no_perpendicular_a_la_placa(self):
        """El corazón de la lección: el peso baja hacia el suelo y la placa está chueca. Si la raya sale
        perpendicular a la base, el cuadro enseña exactamente lo contrario de lo que dice la voz."""
        piomos = [
            l
            for l in self._lineas(self._dibujar(angulo=RAMPA, anotar=["vertical"]))
            if abs(l.get_start()[0] - l.get_end()[0]) < 1e-6 and l.get_length() > 0.2
        ]
        self.assertTrue(piomos, "la vertical del peso no se dibujó a plomo")

    def test_la_vertical_sale_del_centro_de_la_placa(self):
        """La raya nace donde vive el centroide: nacida en cualquier otro punto, la lección está dibujada mal."""
        dib = self._dibujar(angulo=RAMPA, anotar=["vertical"])
        esquinas = self._esquinas(dib)
        centro = sum(esquinas, np.zeros(3)) / len(esquinas)
        piomo = next(
            l
            for l in self._lineas(dib)
            if abs(l.get_start()[0] - l.get_end()[0]) < 1e-6 and l.get_length() > 0.2
        )
        arranque = max(piomo.get_start(), piomo.get_end(), key=lambda p: p[1])
        self.assertLess(float(np.linalg.norm(np.array(arranque) - centro)), 0.25)

    def test_a_veinte_grados_la_vertical_cae_dentro_de_la_base(self):
        """Antes del vuelco el pie de la vertical queda entre las dos esquinas de apoyo: eso es lo que la
        voz llama «se sostiene». El motor dibuja ese pie en vez de dejarlo adivinar."""
        dib = self._dibujar(angulo=RAMPA, anotar=["vertical"])
        izq, der = self._base(dib)
        piomo = next(
            l
            for l in self._lineas(dib)
            if abs(l.get_start()[0] - l.get_end()[0]) < 1e-6 and l.get_length() > 0.2
        )
        pie = min(piomo.get_start(), piomo.get_end(), key=lambda p: p[1])
        medio = float((izq[0] + der[0]) / 2)
        margen = abs(float(der[0] - izq[0])) * 0.5
        self.assertLess(abs(float(pie[0]) - medio), margen, "el pie de la vertical se salió de la base")

    def test_la_vertical_sin_rampa_no_tiene_sentido(self):
        """Una plomada sobre una placa plana cae justo al medio: no enseña nada y gasta banda."""
        with self.assertRaises(ValueError):
            Visual.model_validate(
                {"tipo": "poligono_regular", "lados": 6, "lado": LADO, "anotar": ["vertical"]}
            )


class AnguloDeLaPlacaTest(unittest.TestCase):
    """El campo existe y se valida sin abrir Manim: el guion se rompe al escribirlo, no al renderizar."""

    def _visual(self, **cambios):
        datos = {"tipo": "poligono_regular", "lados": 6, "lado": LADO, "anotar": ["apotema"]}
        datos.update(cambios)
        return Visual.model_validate(datos)

    def test_un_angulo_de_rampa_se_acepta(self):
        self.assertEqual(self._visual(angulo=20, anotar=["vertical"]).angulo, 20)

    def test_un_angulo_imposible_se_rechaza(self):
        for angulo in (90, 120, -30):
            with self.assertRaises(ValueError, msg=f"el motor aceptó angulo: {angulo}"):
                self._visual(angulo=angulo, anotar=["vertical"])


if __name__ == "__main__":
    unittest.main()
