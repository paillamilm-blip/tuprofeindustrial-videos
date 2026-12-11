import unittest

from tpi_videos.temas import ColoresTema

try:
    import manim  # noqa: F401

    MANIM = True
except ImportError:  # el panel y las pruebas corren sin Manim
    MANIM = False

if MANIM:
    import numpy as np
    from manim import Circle, DashedLine, Text

    from tpi_videos.dibujos import ALTO_DIBUJO, poligono_regular
    from tpi_videos.guion import Visual
    from tpi_videos.visuales import MARCAS_POLIGONO, analizar_poligono

ANCHO_HOJA = 7.0
AGUJERO = (10.0, 12.0, 0.0)  # diámetro 10 mm a 12 mm del centro: la placa de la parte 2


@unittest.skipUnless(MANIM, "manim no está instalado")
class MarcasPoligonoTest(unittest.TestCase):
    """Cada marca escribe la cantidad que la voz nombra, con el número que le corresponde.

    La regla de la trilogía: si la voz dice «radio» hablando del agujero, en la placa no puede haber
    una «R ≈ 20 mm» que dice otra cosa.
    """

    def _dibujar(self, lados=6, lado="20 mm", anotar=(), agujero=None):
        figura = analizar_poligono(lados, lado)
        return poligono_regular(figura, list(anotar), ColoresTema(), ANCHO_HOJA, ALTO_DIBUJO, agujero=agujero)

    def _textos(self, dib) -> str:
        return " | ".join(m.original_text for m in dib.mobs.get_family() if isinstance(m, Text))

    # ------------------------------------------------------------------ el área (defecto medido)

    def test_el_area_del_hexagono_es_perimetro_por_apotema_partido_por_dos(self):
        textos = self._textos(self._dibujar(anotar=["area"]))
        self.assertIn("A = 1039,23 mm²", textos, "el área de un hexágono no es el lado al cuadrado")
        self.assertNotIn("400", textos)

    def test_el_area_de_un_cuadrado_sigue_saliendo_el_lado_al_cuadrado(self):
        self.assertIn("A = 25 cm²", self._textos(self._dibujar(4, "5 cm", ["area"])))

    def test_el_area_de_un_triangulo_tambien_es_la_de_la_figura(self):
        # lado 10: perímetro 30, apotema 2,89 → 43,30
        self.assertIn("A = 43,3 cm²", self._textos(self._dibujar(3, "10 cm", ["area"])))

    # ------------------------------------------------------------------ el centroide corrido

    def test_la_marca_centroide_existe(self):
        self.assertIn("centroide", MARCAS_POLIGONO)

    def test_el_centroide_se_escribe_donde_lo_deja_el_agujero(self):
        textos = self._textos(self._dibujar(anotar=["centroide"], agujero=AGUJERO))
        self.assertIn("x̄ = −1,0 mm", textos)

    def test_el_centroide_se_lee_como_se_dice(self):
        """La voz afirma «un milímetro»: si el rótulo dice −0,98 el cuadro desmiente la frase."""
        textos = self._textos(self._dibujar(anotar=["centroide"], agujero=AGUJERO))
        self.assertNotIn("0,98", textos)

    def test_un_salto_chico_se_sigue_escribiendo_como_se_dice(self):
        """Agujero de 6 mm a 16 del centro: 0,45 mm, que a un decimal es «−0,4»."""
        textos = self._textos(self._dibujar(anotar=["centroide"], agujero=(6.0, 16.0, 0.0)))
        self.assertIn("x̄ = −0,4 mm", textos)

    def test_un_salto_de_decimas_no_se_borra_escribiendolo_cero(self):
        """Agujero de 1 mm a 16 del centro: 0,01 mm. Con un decimal diría «0» y la placa sí se corrió."""
        textos = self._textos(self._dibujar(anotar=["centroide"], agujero=(1.0, 16.0, 0.0)))
        self.assertIn("x̄ = −0,01 mm", textos)

    def test_sin_agujero_el_centroide_declara_que_cae_en_el_centro(self):
        self.assertIn("x̄ = 0 mm", self._textos(self._dibujar(anotar=["centroide"])))

    def test_el_centroide_deja_marcados_los_dos_puntos_y_su_salto(self):
        """Sin el centro geométrico al lado, «se corre» no se ve: hace falta el punto de antes."""
        dib = self._dibujar(anotar=["centroide"], agujero=AGUJERO)
        self.assertIn("centroide", dib.partes, "la lupa necesita la parte registrada por su nombre")
        centros = [np.array(m.get_center(), dtype=float) for m in dib.partes["centroide"]]
        self.assertGreaterEqual(len(centros), 2, "hacen falta los dos puntos del salto")
        separacion = max(float(np.linalg.norm(a - b)) for a in centros for b in centros)
        self.assertGreater(separacion, 0.05, "los dos puntos caen encima, no hay salto visible")

    def test_el_salto_amplificado_se_declara_en_el_dibujo(self):
        """Un milímetro en una placa de 40 mm son 9 píxeles: si se amplía, tiene que decir cuánto."""
        textos = self._textos(self._dibujar(anotar=["centroide"], agujero=AGUJERO))
        self.assertIn("×5", textos, "un salto amplificado sin decirlo miente")

    def test_sin_agujero_no_hace_falta_declamarar_nada(self):
        self.assertNotIn("×5", self._textos(self._dibujar(anotar=["centroide"])))

    # ------------------------------------------------------------------ el agujero y sus medidas

    def test_la_marca_distancia_agujero_escribe_el_desplazamiento_del_guion(self):
        self.assertIn("distancia_agujero", MARCAS_POLIGONO)
        textos = self._textos(self._dibujar(anotar=["distancia_agujero"], agujero=AGUJERO))
        self.assertIn("d = 12 mm", textos)

    def test_la_distancia_se_mide_del_centro_a_la_boca_y_no_de_otra_cosita(self):
        dib = self._dibujar(anotar=["distancia_agujero"], agujero=AGUJERO)
        # El brazo es la única punteada que nace en el centro de la placa: las demás salen de la boca o
        # suben desde el brazo hasta su número.
        raya = next(
            t
            for t in dib.trazo[1:]
            if isinstance(t, DashedLine) and np.allclose(np.array(t.get_start(), dtype=float)[:2], 0.0, atol=1e-6)
        )
        figura = analizar_poligono(6, "20 mm")
        anch = np.array(dib.trazo[0].get_anchors())
        centro = anch.mean(axis=0)
        escala = np.linalg.norm(anch[0] - centro) / figura.radio
        largo = float(np.linalg.norm(raya.get_end() - raya.get_start())) / escala
        self.assertAlmostEqual(largo, 12.0, places=1)

    def test_la_marca_radio_boca_anota_el_radio_del_agujero(self):
        self.assertIn("radio_boca", MARCAS_POLIGONO)
        textos = self._textos(self._dibujar(anotar=["radio_boca"], agujero=AGUJERO))
        self.assertIn("r = 5 mm", textos)

    def test_el_radio_de_la_boca_no_compite_con_el_radio_de_la_placa(self):
        """Las dos palabras «radio» en el mismo cuadro es exactamente lo que la parte 2 no puede decir."""
        textos = self._textos(self._dibujar(anotar=["radio_boca"], agujero=AGUJERO))
        self.assertNotIn("R ≈ 20 mm", textos)

    def test_pedir_el_radio_de_la_boca_sin_agujero_se_explica_en_espanol(self):
        with self.assertRaises(ValueError) as ctx:
            self._dibujar(anotar=["radio_boca"])
        self.assertIn("agujero", str(ctx.exception))

    # ------------------------------------------------------------------ las dos aberturas de la llave

    def test_entre_caras_son_dos_apotemas(self):
        self.assertIn("entre_caras", MARCAS_POLIGONO)
        textos = self._textos(self._dibujar(anotar=["entre_caras"]))
        self.assertIn("2a = 34,64 mm", textos)

    def test_entre_esquinas_son_dos_radios(self):
        self.assertIn("entre_esquinas", MARCAS_POLIGONO)
        self.assertIn("2R = 40 mm", self._textos(self._dibujar(anotar=["entre_esquinas"])))

    def test_un_pentagono_no_tiene_caras_paralelas_y_lo_dice(self):
        with self.assertRaises(ValueError) as ctx:
            self._dibujar(5, "20 mm", ["entre_caras"])
        self.assertIn("paralelas", str(ctx.exception))

    def test_un_pentagono_tampoco_tiene_esquinas_opuestas(self):
        with self.assertRaises(ValueError) as ctx:
            self._dibujar(5, "20 mm", ["entre_esquinas"])
        self.assertIn("opuestas", str(ctx.exception))

    # ------------------------------------------------------------------ el guion puede pedirlas

    def test_el_guion_declara_las_marcas_nuevas_sin_rechistar(self):
        for marca in ("centroide", "distancia_agujero", "radio_boca", "entre_caras", "entre_esquinas"):
            visual = Visual(
                tipo="poligono_regular",
                lados=6,
                lado="20 mm",
                agujero="10 mm",
                agujero_en=[12, 0],
                anotar=[marca],
            )
            self.assertEqual(visual.perforacion(), (10.0, 12.0, 0.0), marca)

    def test_todas_las_marcas_nuevas_estan_en_el_catalogo(self):
        self.assertEqual(
            {"centroide", "distancia_agujero", "radio_boca", "entre_caras", "entre_esquinas"}
            - set(MARCAS_POLIGONO),
            set(),
        )

    def test_las_marcas_clasicas_tampoco_se_comen_el_agujero(self):
        """El guion de la parte 2 anota apotema y radio sobre la placa perforada: ahí el aro también estorba."""
        for marca, arranque in (
            ("apotema", "a ≈"),
            ("radio", "R ≈"),
            ("perimetro", "P ="),
            ("area", "A ="),
        ):
            with self.subTest(marca=marca, etiqueta=arranque):
                self._etiqueta_libre(marca, arranque)

    def test_una_marca_nueva_no_tapa_la_figura(self):
        for marca in ("centroide", "distancia_agujero", "radio_boca", "entre_caras", "entre_esquinas"):
            dib = self._dibujar(anotar=[marca], agujero=AGUJERO)
            self.assertLessEqual(dib.mobs.width, ANCHO_HOJA + 1e-6, marca)
            self.assertLessEqual(dib.mobs.height, ALTO_DIBUJO + 1e-6, marca)

    # ------------------------------------------------------------------ el parche no se come la placa

    def test_las_guías_se_pintan_sobre_los_parches(self):
        """Un número no puede borrar una raya: lo garantiza el orden del grupo, no la buena suerte."""
        dib = self._dibujar(anotar=["apotema", "distancia_agujero", "radio_boca"], agujero=AGUJERO)
        tipos = [type(m).__name__ for m in dib.mobs.submobjects]
        papel = tipos.index("VGroup")
        self.assertLess(tipos.index("Polygon"), papel, "la placa quedaría pintada sobre el papel")
        guías = [i for i, t in enumerate(tipos) if t in ("DashedLine", "Arrow")]
        self.assertTrue(guías, "el cuadro no tiene ninguna guía que revisar")
        self.assertLess(papel, min(guías), "una guía bajo el parche desaparece del cuadro")

    def _obstaculos(self, dib):
        """Lo que un parche puede borrar: las aristas de la placa y el aro de la boca.

        Las guías punteadas no entran porque el dibujo las pinta por encima del papel; ese orden lo fija
        `test_las_guías_se_pintan_sobre_los_parches`.
        """
        vertices = np.array(dib.trazo[0].get_anchors())[:, :2]
        tramos = []
        for i, a in enumerate(vertices):
            b = vertices[(i + 1) % len(vertices)]
            if not np.allclose(a, b):
                tramos.append((a, b))
        hueco = dib.partes.get("agujero")
        if hueco is not None:
            aro = next(m for m in hueco.get_family() if isinstance(m, Circle))
            c = aro.get_center()[:2]
            radio = float(np.linalg.norm(aro.get_right() - aro.get_center()))
            giros = np.linspace(0.0, 2 * np.pi, 49)
            orilla = [c + radio * np.array([np.cos(t), np.sin(t)]) for t in giros]
            tramos += list(zip(orilla, orilla[1:], strict=False))
        return tramos

    @staticmethod
    def _se_cruzan(p, q, r, s) -> bool:
        def lado(a, b, c):
            return (c[0] - a[0]) * (b[1] - a[1]) - (b[0] - a[0]) * (c[1] - a[1])

        return lado(p, q, r) * lado(p, q, s) < 0 and lado(r, s, p) * lado(r, s, q) < 0

    def _tapadas(self, dib, etiqueta) -> list:
        """Los trazos que el parche de papel de una etiqueta se comería en el cuadro final."""
        cx, cy = etiqueta.get_center()[:2]
        # _parche forra la etiqueta con 0,16 de papel por lado: eso es lo que tapa, no solo el glifo.
        x0, x1 = cx - etiqueta.width / 2 - 0.16, cx + etiqueta.width / 2 + 0.16
        y0, y1 = cy - etiqueta.height / 2 - 0.16, cy + etiqueta.height / 2 + 0.16
        marco = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
        return [
            (tuple(np.round(a, 2)), tuple(np.round(b, 2)))
            for a, b in self._obstaculos(dib)
            if any(self._se_cruzan(marco[i], marco[(i + 1) % 4], a, b) for i in range(4))
        ]

    def _etiqueta_libre(self, marca: str, empieza: str) -> None:
        dib = self._dibujar(anotar=[marca], agujero=AGUJERO)
        etiqueta = next(
            m
            for m in dib.mobs.get_family()
            if isinstance(m, Text) and m.original_text.startswith(empieza)
        )
        self.assertEqual(self._tapadas(dib, etiqueta), [], f"la etiqueta «{empieza}» se come un trazo")

    def _cuadro_libre(self, dib) -> list:
        return [
            f"«{m.original_text}» se come {len(self._tapadas(dib, m))} trazos"
            for m in dib.mobs.get_family()
            if isinstance(m, Text) and self._tapadas(dib, m)
        ]

    def test_ninguna_marca_nueva_tapa_un_trazo_de_la_placa(self):
        for marca, arranque in (
            ("centroide", "x̄"),
            ("centroide", "×5"),
            ("distancia_agujero", "d ="),
            ("radio_boca", "r ="),
            ("entre_caras", "2a"),
            ("entre_esquinas", "2R"),
        ):
            with self.subTest(marca=marca, etiqueta=arranque):
                self._etiqueta_libre(marca, arranque)

    # ------------------------------------------------------------------ las marcas conviven en el bloque

    def _encimadas(self, dib) -> list:
        """Dos etiquetas no pueden escribirse una sobre otra: el parche de papel borra a la primera."""
        cajas = []
        for m in dib.mobs.get_family():
            if isinstance(m, Text):
                cx, cy = m.get_center()[:2]
                cajas.append(
                    (m.original_text, (cx - m.width / 2, cy - m.height / 2, cx + m.width / 2, cy + m.height / 2))
                )
        return [
            f"«{a}» ✕ «{b}»"
            for i, (a, ca) in enumerate(cajas)
            for b, cb in cajas[i + 1 :]
            if not (ca[2] <= cb[0] or cb[2] <= ca[0] or ca[3] <= cb[1] or cb[3] <= ca[1])
        ]

    def test_las_guías_del_agujero_desembocan_bajo_su_número(self):
        """La banda corre los números y las guías los siguen a buscar: si no, el dato queda flotando."""
        dib = self._dibujar(anotar=["distancia_agujero", "radio_boca"], agujero=AGUJERO)
        guías = [t for t in dib.trazo[1:] if isinstance(t, DashedLine)]
        for arranque in ("d =", "r ="):
            etiqueta = next(
                m
                for m in dib.mobs.get_family()
                if isinstance(m, Text) and m.original_text.startswith(arranque)
            )
            ex, ey = etiqueta.get_center()[:2]
            with self.subTest(etiqueta=arranque):
                cerca = [
                    g
                    for g in guías
                    if abs(float(g.get_end()[0]) - ex) < etiqueta.width / 2 and 0.0 < ey - float(g.get_end()[1]) < 0.4
                ]
                self.assertTrue(cerca, f"«{arranque.strip()}» no tiene una guía que termine bajo él")

    def test_la_banda_no_se_sale_del_panel_cuando_se_piden_varias(self):
        """«P = 6 · 20 = 120 mm» y «A = 1039,23 mm²» miden casi lo que la placa: la fila se reparte o se corta."""
        for marcas in (
            ["perimetro", "area"],
            ["perimetro", "area", "distancia_agujero", "radio_boca"],
        ):
            with self.subTest(marcas=marcas):
                dib = self._dibujar(anotar=marcas, agujero=AGUJERO)
                for m in dib.mobs.get_family():
                    if isinstance(m, Text):
                        self.assertLessEqual(
                            abs(float(m.get_center()[0])) + m.width / 2,
                            ANCHO_HOJA / 2 + 1e-6,
                            f"«{m.original_text}» se sale del panel",
                        )

    def test_cada_marca_sola_deja_el_cuadro_limpio(self):
        """Barrido del catálogo: ninguna etiqueta, pedida sola, se come una arista de la placa.

        Las tres marcas del agujero se revisan sobre la placa perforada porque le miden a la boca; las
        demás, sobre una placa sana, que es el cuadro donde un guion las pide.
        """
        for marca in MARCAS_POLIGONO:
            hueco = AGUJERO if marca in ("distancia_agujero", "radio_boca") else None
            with self.subTest(marca=marca):
                self.assertEqual(self._cuadro_libre(self._dibujar(anotar=[marca], agujero=hueco)), [])

    def test_las_marcas_del_centroide_compuesto_no_se_tapan_entre_si(self):
        """El paso que arma x̄ pide la distancia, el radio de la boca y el punto en el mismo cuadro."""
        for marcas in (
            ["distancia_agujero", "radio_boca"],
            ["distancia_agujero", "radio_boca", "centroide"],
            ["apotema", "centroide"],
        ):
            with self.subTest(marcas=marcas):
                dib = self._dibujar(anotar=marcas, agujero=AGUJERO)
                self.assertEqual(self._encimadas(dib), [], f"{' + '.join(marcas)} se enciman")
                self.assertEqual(self._cuadro_libre(dib), [], f"{' + '.join(marcas)} se come la placa")

    # ------------------------------------------------------------------ la lupa y el número del guion

    def test_el_centroide_esta_entre_las_partes_que_merezcan_lupa(self):
        """La voz dice «el centroide» en el paso uno: ahí la escena tiene que acercarse, no solo teñir."""
        from tpi_videos.escena import CLAVES_DE_ZOOM

        self.assertIn("centroide", CLAVES_DE_ZOOM)

    def test_el_baricentro_lo_calcula_el_guion_desde_su_agujero(self):
        """El número sale de la geometría del Visual, no de lo que alguien escribió a mano en el YAML."""
        visual = Visual(
            tipo="poligono_regular", lados=6, lado="20 mm", agujero="10 mm", agujero_en=[12, 0]
        )
        x_bar, y_bar = visual.baricentro()
        self.assertAlmostEqual(x_bar, -0.98, places=2)
        self.assertEqual(y_bar, 0.0)

    def test_sin_agujero_el_guion_no_inventa_un_baricentro(self):
        self.assertIsNone(Visual(tipo="poligono_regular", lados=6, lado="20 mm").baricentro())


if __name__ == "__main__":
    unittest.main()
