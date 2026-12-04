"""Capas por rol: el texto y las fórmulas siempre por encima de las cajas que los contienen.

En las capturas del estanque y la cañería los chips («área basal», «radio interior») quedaban
tapados por el borde de la tarjeta del dibujo: texto y caja empataban en z_index=0 y decidía el
orden de agregado. Acá se exige el desempate por rol: CAPA_TEXTO sobre CAPA_CAJA.
"""

import unittest

from tpi_videos import componentes as c


class CapasPorRolTest(unittest.TestCase):
    def test_el_texto_nace_por_encima_de_las_cajas(self):
        self.assertEqual(c.texto("hola", 30).z_index, c.CAPA_TEXTO)
        self.assertGreater(c.CAPA_TEXTO, c.CAPA_CAJA)

    def test_el_parrafo_y_la_ecuacion_tambien(self):
        self.assertEqual(c.parrafo("una linea", 30).z_index, c.CAPA_TEXTO)
        self.assertEqual(c.ecuacion(r"V = \pi R^2 H", 30).z_index, c.CAPA_TEXTO)

    def test_el_rotulo_del_chip_gana_a_su_propia_caja(self):
        chip = c.chip("área basal", "#F2A93B")
        caja, etiqueta = chip[0], chip[1]
        self.assertEqual(etiqueta.z_index, c.CAPA_TEXTO)
        self.assertLess(caja.z_index, etiqueta.z_index)

    def test_la_tarjeta_deja_su_contenido_arriba_y_su_caja_abajo(self):
        contenido = c.texto("dato", 30)
        tarjeta = c.tarjeta(contenido, 6.0, "#101820", "#2A3644")
        self.assertEqual(tarjeta[1].z_index, c.CAPA_TEXTO)
        self.assertLessEqual(tarjeta[0].z_index, c.CAPA_CAJA)


class ZonaSeguraTest(unittest.TestCase):
    """El contenido se agrupa y escala en el centro de la banda usable: nunca la invade."""

    def _bulto(self, alto, ancho):
        from manim import Rectangle, VGroup

        return VGroup(Rectangle(width=ancho, height=alto), c.texto("rótulo", 30))

    def test_un_dibujo_demasiado_alto_se_achica_y_centra_en_la_banda(self):
        mob = self._bulto(alto=10, ancho=6)
        c.ajustar_a_zona(mob, alto=4, ancho=7, centro_y=1.0)
        self.assertLessEqual(mob.height, 4 + 1e-6)
        self.assertLessEqual(mob.width, 7 + 1e-6)
        self.assertAlmostEqual(mob.get_center()[1], 1.0, places=6)
        self.assertGreaterEqual(mob.get_bottom()[1], 1.0 - 2 - 1e-6)
        self.assertLessEqual(mob.get_top()[1], 1.0 + 2 + 1e-6)

    def test_un_dibujo_que_ya_cabe_no_se_agranda(self):
        mob = self._bulto(alto=2, ancho=3)
        c.ajustar_a_zona(mob, alto=4, ancho=7, centro_y=0.5)
        self.assertAlmostEqual(mob.height, 2, places=6)
        self.assertAlmostEqual(mob.get_center()[1], 0.5, places=6)

    def test_lo_ancho_tambien_se_recorta(self):
        mob = self._bulto(alto=2, ancho=12)
        c.ajustar_a_zona(mob, alto=4, ancho=7, centro_y=0.0)
        self.assertLessEqual(mob.width, 7 + 1e-6)


class AnclaDeLaIntroTest(unittest.TestCase):
    """El enunciado se ancla en el objeto del ejercicio: su primer dibujo, o el de la promesa."""

    def _paso(self, visual):
        from types import SimpleNamespace

        return SimpleNamespace(visual=visual)

    def test_toma_el_primer_dibujo_del_desarrollo(self):
        from tpi_videos.escena import ancla_del_enunciado

        objeto, otro = object(), object()
        pasos = [self._paso(None), self._paso(objeto), self._paso(otro)]
        gancho = self._paso("promesa")
        self.assertIs(ancla_del_enunciado(pasos, gancho), objeto)

    def test_sin_dibujo_en_pasos_cae_al_de_la_promesa(self):
        from tpi_videos.escena import ancla_del_enunciado

        gancho = self._paso("promesa")
        self.assertEqual(ancla_del_enunciado([self._paso(None)], gancho), "promesa")

    def test_sin_ningun_dibujo_no_inventa_un_ancla(self):
        from tpi_videos.escena import ancla_del_enunciado

        self.assertIsNone(ancla_del_enunciado([self._paso(None)], self._paso(None)))

    def test_un_dibujo_con_reloj_fisico_se_muestra_en_su_planteo(self):
        """El ancla no puede adelantar la meta: una caída se muestra soltada, no llegada."""
        from tpi_videos.dibujos import dibujar_visual
        from tpi_videos.escena import ancla_en_arranque
        from tpi_videos.guion import Visual
        from tpi_videos.temas import ColoresTema

        dib = dibujar_visual(
            Visual.model_validate(
                {"tipo": "carrera_ab", "altura": "20 m", "rivales": ["5 kg", "2 kg"]}
            ),
            ColoresTema(),
            6.0,
            3.2,
        )
        llegada = float(dib.partes["cuerpo_a"].get_center()[1])
        ancla_en_arranque(dib)
        self.assertGreater(
            float(dib.partes["cuerpo_a"].get_center()[1]), llegada + 1.0, "el ancla sigue en la meta"
        )
        self.assertAlmostEqual(float(dib.partes["barra_a"].height), 0.0, places=3)

    def test_un_dibujo_sin_reloj_fisico_no_se_mueve(self):
        """Un sólido o un circuito no tienen «final» que esconder: el ancla los deja como están."""
        from manim import Rectangle, VGroup

        from tpi_videos.dibujos import Dibujo
        from tpi_videos.escena import ancla_en_arranque

        marcadas: list[float] = []
        dib = Dibujo(mobs=VGroup(Rectangle()), vivo=lambda p: marcadas.append(p), fisico=False)
        ancla_en_arranque(dib)
        self.assertEqual(marcadas, [])


class AnclaSinSpoilerTest(unittest.TestCase):
    """Un gráfico ya resuelto bajo el enunciado adelanta la respuesta: el ancla tiene que llegar planteada.

    Los dibujos con reloj físico se resetean solos con ``vivo(0)``; un gráfico de barras no tiene reloj, así
    que ``dibujar_visual`` lo dejaba con sus barras llenas y el número arriba — en el segundo 4 del reel de
    la pareja 3 la lámina ya decía «8» antes de calcularlo. El planteo lo pone el propio dibujo con
    ``arranque``: la miniatura del panel sigue mostrando el dibujo terminado.
    """

    def _barras(self):
        from tpi_videos.dibujos import dibujar_visual
        from tpi_videos.guion import Visual
        from tpi_videos.temas import ColoresTema

        return dibujar_visual(
            Visual.model_validate({"tipo": "barras", "categorias": ["16% de 50 8", "50% de 16 8"]}),
            ColoresTema(),
            6.0,
            3.2,
        )

    def test_las_barras_llegan_bajas_al_enunciado(self):
        from tpi_videos.escena import ancla_en_arranque

        dib = self._barras()
        barras = dib.trazo[3:]  # tras eje_x, eje_y y las guías vienen las barras, en orden
        llenas = [float(b[0].height) for b in barras]
        ancla_en_arranque(dib)
        plantadas = [float(b[0].height) for b in barras]
        self.assertGreater(max(llenas), 1.0, "el dibujo terminado no tenía barras que bajar")
        for antes, despues in zip(llenas, plantadas):
            self.assertLess(despues, antes * 0.25, "la barra sigue mostrando su altura")

    def test_el_numero_de_la_barra_no_se_ve_en_el_enunciado(self):
        from tpi_videos.escena import ancla_en_arranque

        dib = self._barras()
        valor = dib.partes["ocho"]  # el rótulo del número, registrado por la lupa léxica
        self.assertEqual(float(valor.fill_opacity), 1.0)
        ancla_en_arranque(dib)
        self.assertEqual(float(valor.fill_opacity), 0.0, "el valor sigue impreso bajo la barra")

    def test_sin_ancla_el_grafico_sigue_mostrando_su_altura(self):
        # La tarjeta del panel se ve terminada a propósito: el planteo sólo lo pide la intro.
        dib = self._barras()
        self.assertGreater(float(dib.trazo[3][0].height), 1.0)

    def test_un_dibujo_sin_arranque_no_se_toca(self):
        from manim import Rectangle, VGroup

        from tpi_videos.dibujos import Dibujo
        from tpi_videos.escena import ancla_en_arranque

        rect = Rectangle(width=2.0, height=1.0)
        dib = Dibujo(mobs=VGroup(rect))
        ancla_en_arranque(dib)
        self.assertAlmostEqual(float(rect.height), 1.0, places=6)


class GraficoFuncionSinSpoilerTest(unittest.TestCase):
    """``grafico_funcion`` es el dibujo más usado del repo y el que más se ve bajo el enunciado.

    Un ``marcar: [5.0]`` es el cero de la función: el ejercicio consiste en hallarlo. Si el ancla lo
    muestra con su punto y su número, el reel entrega la respuesta en el segundo 4 y el paso 1 llega tarde.
    El planteo de este dibujo es la lámina sin marcas: ejes, graduación y curva.
    """

    def _recta(self):
        from tpi_videos.dibujos import dibujar_visual
        from tpi_videos.guion import Visual
        from tpi_videos.temas import ColoresTema

        return dibujar_visual(
            Visual.model_validate(
                {
                    "tipo": "grafico_funcion",
                    "funcion": "2*x - 10",
                    "variable": "x",
                    "rango": [0.0, 10.0],
                    "marcar": [5.0],
                }
            ),
            ColoresTema(),
            6.0,
            3.2,
        )

    def _piezas(self, grupo):
        return [m for m in grupo.get_family() if m is not grupo]

    def _visibles(self, grupo):
        return [
            m
            for m in self._piezas(grupo)
            if float(m.get_fill_opacity()) > 0 or float(m.get_stroke_opacity()) > 0
        ]

    def test_el_punto_marcado_llega_tapado_al_enunciado(self):
        from tpi_videos.escena import ancla_en_arranque

        dib = self._recta()
        marcas = dib.aparece[-1]  # aparece = [numeros, nombres, marcas]
        self.assertTrue(self._visibles(marcas), "el gráfico ya nacía sin marcas que tapar")
        ancla_en_arranque(dib)
        self.assertEqual(
            self._visibles(marcas), [], "bajo el enunciado todavía se ven puntos, guías o su número"
        )

    def test_la_curva_y_los_ejes_sigue_viendose(self):
        from tpi_videos.escena import ancla_en_arranque

        dib = self._recta()
        ancla_en_arranque(dib)
        self.assertGreater(float(dib.partes["curva"].get_stroke_opacity()), 0.5, "el ancla se quedó vacía")

    def test_sin_ancla_el_grafico_sigue_mostrando_su_cero(self):
        dib = self._recta()
        self.assertTrue(self._visibles(dib.aparece[-1]))


class RepartoDeLaIntroTest(unittest.TestCase):
    """Con ancla, el texto va arriba y el dibujo abajo, los dos dentro de la zona segura."""

    SUP, INF, AIRE = 4.75, -2.4, 0.28

    def _reparto(self, con_ancla):
        return c.reparto_de_intro(
            y_superior=self.SUP, y_inferior=self.INF, con_ancla=con_ancla, aire=self.AIRE
        )

    def test_el_ancla_se_apoya_en_el_filo_de_abajo_de_la_zona(self):
        _, ancla = self._reparto(True)
        centro, alto = ancla
        self.assertAlmostEqual(centro - alto / 2, self.INF, places=6)
        self.assertGreater(alto, 0)

    def test_el_texto_queda_arriba_del_ancla_con_aire(self):
        texto, ancla = self._reparto(True)
        centro_t, alto_t = texto
        centro_a, alto_a = ancla
        self.assertLessEqual(centro_t + alto_t / 2, self.SUP + 1e-6)
        self.assertGreaterEqual(centro_t - alto_t / 2, centro_a + alto_a / 2 + self.AIRE - 1e-6)

    def test_sin_ancla_el_texto_usa_toda_la_zona(self):
        texto, ancla = self._reparto(False)
        centro, alto = texto
        self.assertIsNone(ancla)
        self.assertAlmostEqual(centro, (self.SUP + self.INF) / 2, places=6)
        self.assertAlmostEqual(alto, self.SUP - self.INF, places=6)


if __name__ == "__main__":
    unittest.main()