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

    def test_un_dibujo_sin_reloj_fisico_tambien_se_planta(self):
        """Un recorrido que se estira a la voz (tangente, área) también es un recorrido que no corrió.

        Plantarlo era la regla vieja («el ancla los deja como están»), y con esa ``pose_final`` en 1.0 el
        paso 1 creía que la tangente ya había barrido: la dejaba plana en el borde final. Lo que no tiene
        recorrido —un sólido, un circuito— queda igual, y eso lo vigila
        ``test_barrido_desde_el_ancla.test_un_dibujo_sin_recorrido_conserva_su_pose_final``.
        """
        from manim import Rectangle, VGroup

        from tpi_videos.dibujos import Dibujo
        from tpi_videos.escena import ancla_en_arranque

        marcadas: list[float] = []
        dib = Dibujo(mobs=VGroup(Rectangle()), vivo=lambda p: marcadas.append(p), fisico=False)
        ancla_en_arranque(dib)
        self.assertEqual(marcadas, [0.0])
        self.assertEqual(dib.pose_final, 0.0)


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


class PlanteoDeLosNumerosCalculadosTest(unittest.TestCase):
    """Todo dibujo que imprime un número se lo tapa al enunciado: el planteo son los datos, no el resultado.

    ``barras`` y ``grafico_funcion`` ya traían su ``arranque``. Torta, venn, círculo trigonométrico, sólido,
    la búsqueda de ángulo y el proyectil no: nacían con su porcentaje, su total, su seno, su área, su acierto
    y su alcance ya escritos, así que el reel los mostraba en el segundo 4 y el paso 1 llegaba tarde a decir
    lo que se veía.
    """

    def _visual(self, datos: dict):
        from tpi_videos.dibujos import dibujar_visual
        from tpi_videos.guion import Visual
        from tpi_videos.temas import ColoresTema

        return dibujar_visual(Visual.model_validate(datos), ColoresTema(), 7.6, 3.2)

    def _letras(self, dib) -> list[str]:
        from manim import Text

        return [
            str(m.original_text)
            for m in dib.mobs.get_family()
            if isinstance(m, Text) and float(m.get_fill_opacity()) > 0.05
        ]

    def test_la_torta_plantea_con_sus_nombres_sin_sus_porcentajes(self):
        from tpi_videos.escena import ancla_en_arranque

        dib = self._visual({"tipo": "torta", "categorias": ["Fútbol 12", "Baile 8", "Otros 5"]})
        antes = self._letras(dib)
        self.assertTrue(
            [t for t in antes if any(p in t for p in ("48", "32", "20"))],
            f"la torta no llegaba a pintar sus porcentajes: {antes}",
        )
        ancla_en_arranque(dib)
        despues = self._letras(dib)
        self.assertFalse(
            [t for t in despues if any(p in t for p in ("48", "32", "20"))],
            f"bajo el enunciado todavía se lee el porcentaje calculado: {despues}",
        )
        self.assertTrue(any("Fútbol" in t for t in despues), "el ancla quedó sin sus categorías")
        self.assertTrue(any("100%" in t for t in despues), "el núcleo no es spoiler: dice que las porciones son el todo")

    def test_el_venn_tapa_su_total_y_deja_los_datos(self):
        from tpi_videos.escena import ancla_en_arranque

        dib = self._visual(
            {"tipo": "venn", "solo_a": 5, "solo_b": 3, "ambos": 2, "fuera": 4, "anotar": ["total"]}
        )
        self.assertTrue([t for t in self._letras(dib) if "total" in t], "el venn no anotaba su total")
        ancla_en_arranque(dib)
        despues = self._letras(dib)
        self.assertFalse([t for t in despues if "total" in t], f"el total se suma solo: {despues}")
        for dato in ("5", "3", "2", "4"):
            self.assertIn(dato, despues, f"se fue un dato que el guion dio: {despues}")

    def test_la_etiqueta_tapada_se_lleva_su_parche(self):
        """El trozo de papel del rótulo se tapa con él: si no, queda una pastilla blanca flotando en la hoja."""
        from manim import Rectangle, Text

        from tpi_videos.escena import ancla_en_arranque

        dib = self._visual({"tipo": "venn", "solo_a": 5, "solo_b": 3, "ambos": 2, "anotar": ["total"]})
        total = next(
            m for m in dib.mobs.get_family() if isinstance(m, Text) and "total" in str(m.original_text)
        )
        centro = total.get_center()
        ancla_en_arranque(dib)
        parches_del_total = [
            m
            for m in dib.mobs.get_family()
            if isinstance(m, Rectangle)
            and abs(float(m.get_center()[0]) - centro[0]) < 0.05
            and abs(float(m.get_center()[1]) - centro[1]) < 0.05
        ]
        self.assertTrue(parches_del_total, "no encontraba el parche del total")
        for parche in parches_del_total:
            self.assertEqual(float(parche.get_fill_opacity()), 0.0, "el parche del total sigue impreso")

    def test_el_circulo_trig_llega_sin_su_seno_al_enunciado(self):
        from tpi_videos.escena import ancla_en_arranque

        dib = self._visual({"tipo": "circulo_trig", "angulo": 30, "anotar": ["seno"]})
        antes = self._letras(dib)
        self.assertTrue([t for t in antes if "sen" in t], f"el círculo no anotaba su seno: {antes}")
        ancla_en_arranque(dib)
        despues = self._letras(dib)
        self.assertFalse([t for t in despues if "sen" in t], f"el valor del seno es lo que hay que hallar: {despues}")
        self.assertTrue(any("30" in t for t in despues), "el ángulo, que es el dato, se fue con el valor")

    def test_el_solido_plantea_con_sus_medidas_sin_su_area(self):
        from tpi_videos.escena import ancla_en_arranque

        dib = self._visual(
            {"tipo": "solido", "figura": "cilindro", "radio": "3 cm", "altura": "5 cm", "anotar": ["area"]}
        )
        antes = self._letras(dib)
        self.assertTrue([t for t in antes if t.strip().startswith("A ")], f"el sólido no anotaba su área: {antes}")
        ancla_en_arranque(dib)
        despues = self._letras(dib)
        self.assertFalse([t for t in despues if t.strip().startswith("A ")], f"el área ya está respondida: {despues}")
        self.assertTrue(any(t.strip().startswith("r") for t in despues), "el radio es el dato: tenía que quedar")
        self.assertTrue(any(t.strip().startswith("h") for t in despues), "la altura es el dato: tenía que quedar")

    def test_la_busqueda_de_angulo_plantea_sin_su_acierto(self):
        """Su reloj no es «físico», así que el planteo lo tiene que declarar el dibujo: si no, el ancla
        muestra la última prueba entrando al blanco y el paso 1 se dedica a contar lo que ya se ve."""
        from tpi_videos.escena import ancla_en_arranque

        dib = self._visual(
            {"tipo": "optimizacion_en_vivo", "velocidad": "24 m/s", "blanco": 55.0, "primer_angulo": 12}
        )
        antes = self._letras(dib)
        self.assertTrue([t for t in antes if "BLANCO" in t and "EN" in t], f"no llegaba al acierto: {antes}")
        ancla_en_arranque(dib)
        despues = self._letras(dib)
        self.assertFalse([t for t in despues if "EN EL BLANCO" in t], f"el acierto está escrito: {despues}")
        self.assertFalse([t for t in despues if "24 DE 24" in t], f"la búsqueda aparece terminada: {despues}")
        self.assertTrue(any("INTENTO" in t for t in despues), "el planteo debía mostrar el primer intento")

    def test_el_proyectil_plantea_con_su_angulo_sin_su_altura_ni_su_alcance(self):
        """``vivo`` sólo mueve la bola, así que las etiquetas calculadas no se esconden solas.

        El ángulo es el dato del enunciado: se queda. La altura y el alcance llevan tilde de aproximación
        porque el motor los resolvió, y eso es justo lo que el paso tiene que ganar con su voz.
        """
        from tpi_videos.escena import ancla_en_arranque

        dib = self._visual(
            {"tipo": "proyectil", "velocidad": "24 m/s", "angulo": 35, "anotar": ["alcance", "altura_maxima"]}
        )
        antes = self._letras(dib)
        self.assertTrue([t for t in antes if "d ≈" in t], f"el proyectil no anotaba su alcance: {antes}")
        self.assertTrue([t for t in antes if "h ≈" in t], f"el proyectil no anotaba su altura: {antes}")
        ancla_en_arranque(dib)
        despues = self._letras(dib)
        self.assertFalse([t for t in despues if "d ≈" in t], f"el alcance está respondido bajo el enunciado: {despues}")
        self.assertFalse([t for t in despues if "h ≈" in t], f"la altura está respondida bajo el enunciado: {despues}")
        self.assertTrue(any("35" in t for t in despues), "el ángulo es el dato: tenía que quedar plantado")


class PoseDelAnclaTest(unittest.TestCase):
    """El ancla replantada no puede afirmar que su física ya corrió.

    ``ancla_en_arranque`` devolvía el reloj al instante cero pero dejaba ``pose_final`` en 1.0, y el primer
    paso copiaba ese valor creyendo que el recorrido ya se había mostrado: la caída quedaba planteada en el
    enunciado y congelada en el paso, sin animarse nunca. ``hereda_el_recorrido`` es lo que el paso mira para
    decidir si toma la pose del dibujo anterior o corre la física con su propia voz.
    """

    CARRERA = {"tipo": "carrera_ab", "altura": "20 m", "rivales": ["5 kg", "2 kg"]}

    def _visual(self, datos: dict):
        from tpi_videos.dibujos import dibujar_visual
        from tpi_videos.guion import Visual
        from tpi_videos.temas import ColoresTema

        return dibujar_visual(Visual.model_validate(datos), ColoresTema(), 7.6, 3.2)

    def test_un_reloj_replantado_queda_en_el_instante_cero(self):
        from tpi_videos.escena import ancla_en_arranque, hereda_el_recorrido

        dib = self._visual(self.CARRERA)
        ancla_en_arranque(dib)
        self.assertEqual(dib.pose_final, 0.0, "el paso siguiente heredaría una caída terminada")
        self.assertFalse(
            hereda_el_recorrido(previo=dib, dibujo=self._visual(self.CARRERA)),
            "el paso 1 congela la carrera en vez de correrla con su voz",
        )

    def test_un_dibujo_que_no_tiene_reloj_no_decide_nada(self):
        from tpi_videos.escena import hereda_el_recorrido

        nuevo = self._visual(self.CARRERA)
        self.assertFalse(hereda_el_recorrido(previo=None, dibujo=nuevo), "sin anterior no hay qué heredar")
        barras = self._visual({"tipo": "barras", "categorias": ["16% de 50 8", "50% de 16 8"]})
        self.assertFalse(hereda_el_recorrido(previo=barras, dibujo=nuevo), "un gráfico sin reloj nunca recorrió nada")

    def test_el_paso_siguiente_de_un_reloj_terminado_sigue_desde_ahi(self):
        from tpi_videos.escena import hereda_el_recorrido

        dib = self._visual(self.CARRERA)
        dib.vivo(1.0)
        dib.pose_final = 1.0
        nuevo = self._visual(self.CARRERA)
        self.assertTrue(
            hereda_el_recorrido(previo=dib, dibujo=nuevo), "la carrera del paso anterior no se vuelve a correr"
        )
        dib.pose_final = 0.6  # la voz se cortó a mitad: el paso siguiente toma desde ese instante
        self.assertTrue(hereda_el_recorrido(previo=dib, dibujo=nuevo))

    def test_un_cuerpo_3d_si_se_mueve_porque_va_a_su_vista_nueva(self):
        from tpi_videos.escena import hereda_el_recorrido

        dib = self._visual(self.CARRERA)
        dib.vivo(1.0)
        dib.pose_final = 1.0
        giro = self._visual(self.CARRERA)
        giro.vista_final = "lateral"
        self.assertFalse(
            hereda_el_recorrido(previo=dib, dibujo=giro), "una vista nueva congelada no muestra el giro"
        )


if __name__ == "__main__":
    unittest.main()