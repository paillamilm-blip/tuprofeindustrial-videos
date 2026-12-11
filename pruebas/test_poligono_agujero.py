import unittest

from pydantic import ValidationError
from tpi_videos.temas import ColoresTema

try:
    import manim  # noqa: F401

    MANIM = True
except ImportError:  # el panel y las pruebas corren sin Manim
    MANIM = False

if MANIM:
    import numpy as np

    from tpi_videos.dibujos import ALTO_DIBUJO, dibujar_visual, poligono_regular
    from tpi_videos.escena import CLAVES_DE_ZOOM
    from tpi_videos.guion import Visual
    from tpi_videos.visuales import analizar_agujero, analizar_poligono

ANCHO_HOJA = 7.0  # el ancho útil de la hoja cuadriculada (componentes.ANCHO_UTIL)
LADO = "20 mm"  # el hexágono de la trilogía: apotema 17,32 mm


def _dentro_del_contorno(contorno, punto) -> bool:
    """Si el punto cae adentro de la figura: convexa, así que basta el mismo signo en todos los bordes."""
    vertices = np.array(contorno.get_anchors())[:, :2]
    n = len(vertices)
    signos = set()
    for i in range(n):
        a, b = vertices[i], vertices[(i + 1) % n]
        cruz = float((b[0] - a[0]) * (punto[1] - a[1]) - (b[1] - a[1]) * (punto[0] - a[0]))
        if abs(cruz) > 1e-9:
            signos.add(1 if cruz > 0 else -1)
    return len(signos) <= 1


@unittest.skipUnless(MANIM, "manim no está instalado")
class PoligonoAgujeroTest(unittest.TestCase):
    """La placa perforada del guion: el agujero se dibuja, se indica y no asoma por una arista."""

    def _visual(self, **cambios):
        datos = {"tipo": "poligono_regular", "lados": 6, "lado": LADO}
        return Visual(**{**datos, **cambios})

    def _dibujar(self, figura_kwargs, agujero=None, anotar=("apotema",)):
        visual = self._visual(**figura_kwargs)
        return poligono_regular(
            visual.poligono(),
            list(anotar),
            ColoresTema(),
            ANCHO_HOJA,
            ALTO_DIBUJO,
            "#FFFFFF",
            agujero=agujero,
        )

    # ----------------------------------------------------------------------------------

    def test_el_guion_declara_el_agujero_con_su_diametro_y_su_sitio(self):
        visual = self._visual(agujero="10 mm", agujero_en=[12, 0])
        self.assertEqual(visual.agujero, "10 mm")
        self.assertEqual(list(visual.agujero_en), [12.0, 0.0])

    def test_sin_sitio_declurado_el_agujero_va_al_centro_de_la_placa(self):
        self.assertEqual(self._visual(agujero="10 mm").agujero_en, None)
        self.assertEqual(analizar_agujero(analizar_poligono(6, LADO), "10 mm", None)[1:], (0.0, 0.0))

    def test_el_agujero_central_cabe_hasta_el_limite_de_la_apotema(self):
        figura = analizar_poligono(6, LADO)
        diametro, x, y = analizar_agujero(figura, "10 mm", None)
        self.assertAlmostEqual(diametro, 10.0)
        self.assertLessEqual(diametro / 2, figura.apotema)

    def test_un_agujero_mas_grande_que_la_placa_se_rechaza(self):
        with self.assertRaises(ValueError) as error:
            analizar_agujero(analizar_poligono(6, LADO), "40 mm", None)
        self.assertIn("40", str(error.exception))

    def test_un_agujero_que_asoma_por_una_arista_se_rechaza(self):
        """A 15 mm del centro, un agujero de 10 ya muerde las dos aristas del vértice: no es placa."""
        with self.assertRaises(ValueError) as error:
            self._visual(agujero="10 mm", agujero_en=[15, 0])
        self.assertIn("arista", str(error.exception))

    def test_el_mismo_agujero_a_doce_milimetros_si_cabe(self):
        figura = analizar_poligono(6, LADO)
        diametro, x, y = analizar_agujero(figura, "10 mm", [12, 0])
        self.assertAlmostEqual(x, 12.0)
        self.assertAlmostEqual(y, 0.0)
        self.assertLess(diametro / 2, figura.apotema)

    def test_el_agujero_se_dibuja_como_un_circulo_abierto_en_su_sitio(self):
        figura = analizar_poligono(6, LADO)
        dib = self._dibujar({"agujero": "10 mm", "agujero_en": [12, 0]}, agujero=(10.0, 12.0, 0.0))
        self.assertIn("agujero", dib.partes, "la voz dice «agujero» y hay que señalarlo")
        grupo = dib.partes["agujero"]
        aros = [m for m in grupo.get_family() if isinstance(m, manim.Circle)]
        self.assertTrue(aros, "el agujero necesita su círculo")

        contorno = dib.trazo[0]
        vertices = np.array(contorno.get_anchors())
        centro = vertices.mean(axis=0)
        mm_a_pantalla = float(np.linalg.norm(vertices[0] - centro)) / figura.radio
        esperado = (10.0 / 2) * mm_a_pantalla
        radio_dibujado = float(np.linalg.norm(aros[0].get_right() - aros[0].get_center()))
        self.assertAlmostEqual(radio_dibujado, esperado, places=3)
        sitio_esperado = centro + np.array([12.0 * mm_a_pantalla, 0.0, 0.0])
        self.assertLess(float(np.linalg.norm(aros[0].get_center() - sitio_esperado)), 1e-6)
        self.assertTrue(_dentro_del_contorno(contorno, aros[0].get_center()))

        # La lupa de objeto se dispara por el nombre de la parte, no por la forma del dibujo.
        self.assertIn("hueco", CLAVES_DE_ZOOM, "hueco ya era lupa antes de esta tanda")
        self.assertIn("agujero", CLAVES_DE_ZOOM)

    def test_sin_agujero_el_dibujo_no_gana_partes_ni_circulos(self):
        con = self._dibujar({"agujero": "10 mm", "agujero_en": [12, 0]}, agujero=(10.0, 12.0, 0.0))
        sin = self._dibujar({}, agujero=None)
        self.assertNotIn("agujero", sin.partes)
        self.assertEqual(len(con.partes) - len(sin.partes), 1)

    def test_dibujar_visual_lleva_el_agujero_del_guion_al_dibujo(self):
        visual = self._visual(agujero="10 mm", agujero_en=[12, 0], anotar=["apotema"])
        dib = dibujar_visual(visual, ColoresTema(), ANCHO_HOJA, ALTO_DIBUJO, "#FFFFFF")
        self.assertIn("agujero", dib.partes)

    def test_la_etiqueta_de_la_apotema_no_tapa_ninguna_arista(self):
        self._sin_aristas_tapadas(["apotema"], "a ≈")

    def test_la_etiqueta_del_radio_no_tapa_ninguna_arista(self):
        self._sin_aristas_tapadas(["radio"], "R ≈")

    def _sin_aristas_tapadas(self, anotar, empieza):
        """El número va pegado a su raya, pero sobre papel limpio: si una arista pasa por debajo, el
        parche de papel se la come y la figura se lee cortada."""
        esquinas = (
            manim.UP + manim.LEFT,
            manim.UP + manim.RIGHT,
            manim.DOWN + manim.RIGHT,
            manim.DOWN + manim.LEFT,
        )
        for lados in (3, 4, 5, 6, 8):
            visual = Visual(tipo="poligono_regular", lados=lados, lado=LADO, anotar=anotar)
            dib = poligono_regular(
                visual.poligono(), anotar, ColoresTema(), ANCHO_HOJA, ALTO_DIBUJO, "#FFFFFF"
            )
            vertices = np.array(dib.trazo[0].get_anchors())[:, :2]
            rótulos = [m for m in dib.mobs.get_family() if isinstance(m, manim.Text)]
            etiqueta = next(m for m in rótulos if m.original_text.startswith(empieza))
            caja = np.array([etiqueta.get_corner(e)[:2] for e in esquinas])
            # _parche forra la etiqueta con 0,16 de papel: eso es lo que tapa, no solo el glifo.
            x0 = float(caja[:, 0].min()) - 0.16
            x1 = float(caja[:, 0].max()) + 0.16
            y0 = float(caja[:, 1].min()) - 0.16
            y1 = float(caja[:, 1].max()) + 0.16
            n = len(vertices)
            for i in range(n):
                a, b = vertices[i], vertices[(i + 1) % n]
                if np.allclose(a, b):
                    continue  # manim repite cada ancla al cerrar el polígono
                tramo = np.linspace(0.0, 1.0, 200)[:, None]
                puntos = a + tramo * (b - a)
                pisa = (
                    (puntos[:, 0] > x0)
                    & (puntos[:, 0] < x1)
                    & (puntos[:, 1] > y0)
                    & (puntos[:, 1] < y1)
                )
                self.assertFalse(
                    bool(pisa.any()),
                    f"con {lados} lados «{etiqueta.original_text}» se posta sobre una arista "
                    f"(x {x0:.2f}..{x1:.2f}, y {y0:.2f}..{y1:.2f})",
                )


if __name__ == "__main__":
    unittest.main()
